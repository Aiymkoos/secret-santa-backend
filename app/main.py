import hashlib
import hmac
import os
import secrets
import time
from datetime import date, datetime, timedelta, timezone
from typing import Annotated, Literal
from urllib.parse import urlsplit

import jwt
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from pydantic import BaseModel, EmailStr, Field, HttpUrl, field_validator, model_validator
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from .db import get_db
from .models import Assignment, AuthSession, Exclusion, Group, Member, Message, Notification, User, Wish
from .security import enforce_limits
from .services import auto_draw_due_groups, current_business_date, execute_draw_for_group, notify_giver_if_drawn

secret = os.environ.get("JWT_SECRET", "")
if len(secret) < 32:
    raise RuntimeError("Set JWT_SECRET to a unique random secret of at least 32 characters")
token_minutes = int(os.getenv("ACCESS_TOKEN_MINUTES", "60"))
passwords = PasswordHash.recommended()
dummy_password_hash = passwords.hash(secrets.token_urlsafe(32))
bearer = HTTPBearer(auto_error=False)
app = FastAPI(title="Тайный Санта API", version="0.3.0")

origins = [s.strip() for s in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if s.strip()]
if os.getenv("APP_ENV") == "production":

    def valid_origin(origin: str) -> bool:
        value = urlsplit(origin)
        return (
            value.scheme == "https"
            and bool(value.hostname)
            and not value.username
            and not value.password
            and value.path == ""
            and not value.query
            and not value.fragment
        )

    if not origins or any(not valid_origin(origin) for origin in origins):
        raise RuntimeError("Production CORS_ORIGINS must contain explicit HTTPS origins without paths")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def prevent_caching(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


DB = Annotated[Session, Depends(get_db)]


@app.get("/health/live", tags=["health"])
def health_live():
    return {"status": "ok"}


@app.get("/health/ready", tags=["health"])
def health_ready(db: DB):
    try:
        db.execute(select(1))
    except SQLAlchemyError:
        raise HTTPException(503, "База данных недоступна")
    return {"status": "ok"}


# ---------- Schemas ----------


class Register(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    name: str = Field(min_length=1, max_length=100)


class Login(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)


class TelegramAuthIn(BaseModel):
    id: int
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str | None = Field(default=None, max_length=100)
    username: str | None = Field(default=None, max_length=100)
    # Kept as the raw string: the signature is computed over the exact value Telegram sent,
    # and URL normalization (HttpUrl) could change it and break verification.
    photo_url: str | None = Field(default=None, max_length=2048)
    auth_date: int
    hash: str = Field(min_length=64, max_length=64)

    @field_validator("photo_url")
    @classmethod
    def https_photo(cls, value: str | None) -> str | None:
        if value is not None and not value.startswith("https://"):
            raise ValueError("photo_url должен начинаться с https://")
        return value


class Profile(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    avatar_url: HttpUrl | None = None


class GroupIn(BaseModel):
    title: str = Field(min_length=1, max_length=150)
    budget: int = Field(ge=0, le=1_000_000_000, description="Целые единицы валюты")
    currency: str = Field(min_length=3, max_length=3, pattern=r"^[A-Z]{3}$")
    draw_date: date
    gift_date: date

    @model_validator(mode="after")
    def dates(self):
        if self.gift_date < self.draw_date:
            raise ValueError("Дата вручения должна быть не раньше даты жеребьёвки")
        return self


class JoinIn(BaseModel):
    code: str = Field(min_length=1, max_length=32)


class WishIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    comment: str | None = Field(default=None, max_length=2000)
    link: HttpUrl | None = None
    is_anti_wish: bool = False


class ExclusionIn(BaseModel):
    giver_id: int
    receiver_id: int
    mutual: bool = True


class MessageIn(BaseModel):
    text: str = Field(min_length=1, max_length=4000)


class StatusIn(BaseModel):
    kind: Literal["bought", "received"]
    value: bool


class DeleteAccount(BaseModel):
    password: str | None = Field(default=None, max_length=128)


# ---------- Helpers ----------


def verify_telegram_payload(data: TelegramAuthIn) -> None:
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not bot_token:
        raise HTTPException(503, "Вход через Telegram не настроен на сервере")
    if abs(int(time.time()) - data.auth_date) > 86400:
        raise HTTPException(401, "Данные Telegram устарели")
    fields = {"id": str(data.id), "first_name": data.first_name, "auth_date": str(data.auth_date)}
    for key in ("last_name", "username", "photo_url"):
        value = getattr(data, key)
        if value is not None:
            fields[key] = value
    check_string = "\n".join(f"{k}={fields[k]}" for k in sorted(fields))
    secret_key = hashlib.sha256(bot_token.encode("utf-8")).digest()
    expected_hash = hmac.new(secret_key, check_string.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected_hash, data.hash.lower()):
        raise HTTPException(401, "Неверная подпись Telegram")


def current_user(db: DB, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> User:
    error = HTTPException(status_code=401, detail="Необходим вход")
    if not credentials:
        raise error
    try:
        payload = jwt.decode(
            credentials.credentials,
            secret,
            algorithms=["HS256"],
            options={"require": ["exp", "sub", "iat", "jti"]},
        )
        user = db.get(User, int(payload["sub"]))
        session_id = hashlib.sha256(str(payload["jti"]).encode("utf-8")).hexdigest()
    except (jwt.InvalidTokenError, ValueError, KeyError, TypeError):
        raise error
    if not user or user.is_deleted:
        raise error
    session = db.scalar(
        select(AuthSession).where(
            AuthSession.id == session_id,
            AuthSession.user_id == user.id,
            AuthSession.expires_at > datetime.now(timezone.utc),
        )
    )
    if not session:
        raise error
    return user


Current = Annotated[User, Depends(current_user)]


def user_data(u: User) -> dict:
    return {"id": u.id, "name": u.name, "avatar_url": u.avatar_url}


def me_data(u: User) -> dict:
    return {**user_data(u), "email": u.email, "telegram_id": u.telegram_id}


def group_data(g: Group, user: User) -> dict:
    return {
        "id": g.id,
        "title": g.title,
        "budget": g.budget,
        "currency": g.currency,
        "draw_date": g.draw_date,
        "gift_date": g.gift_date,
        "status": g.status,
        "role": "organizer" if g.owner_id == user.id else "member",
        "invite_code": g.invite_code,
    }


def member_group(db: Session, group_id: int, user: User, lock: bool = False) -> Group:
    stmt = select(Group).where(Group.id == group_id)
    if lock:
        stmt = stmt.with_for_update()
    group = db.scalar(stmt)
    if not group or not db.scalar(select(Member.id).where(Member.group_id == group_id, Member.user_id == user.id)):
        raise HTTPException(404, "Группа не найдена")
    return group


def owner_only(group: Group, user: User) -> None:
    if group.owner_id != user.id:
        raise HTTPException(403, "Только организатор может выполнить это действие")


def wish_data(w: Wish) -> dict:
    return {"id": w.id, "title": w.title, "comment": w.comment, "link": w.link, "is_anti_wish": w.is_anti_wish}


def token(user: User, db: Session) -> dict:
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=token_minutes)
    jti = secrets.token_urlsafe(32)
    db.add(AuthSession(id=hashlib.sha256(jti.encode()).hexdigest(), user_id=user.id, created_at=now, expires_at=expires))
    db.commit()
    return {
        "access_token": jwt.encode({"sub": str(user.id), "iat": now, "exp": expires, "jti": jti}, secret, algorithm="HS256"),
        "token_type": "bearer",
    }


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


# ---------- Auth ----------


@app.post("/api/auth/register", status_code=201)
def register(data: Register, request: Request, db: DB):
    enforce_limits(secret, "register", client_ip(request))
    name = data.name.strip()
    if not name:
        raise HTTPException(422, "Имя не может быть пустым")
    user = User(email=data.email.lower(), name=name, password_hash=passwords.hash(data.password))
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Эта почта уже зарегистрирована")
    return token(user, db)


@app.post("/api/auth/login")
def login(data: Login, request: Request, db: DB):
    email = data.email.lower()
    enforce_limits(secret, "login", client_ip(request), email)
    user = db.scalar(select(User).where(User.email == email))
    usable = user is not None and user.password_hash is not None and not user.is_deleted
    valid = passwords.verify(data.password, user.password_hash if usable else dummy_password_hash)
    if not usable or not valid:
        raise HTTPException(401, "Неверная почта или пароль")
    return token(user, db)


@app.post("/api/auth/telegram")
def login_telegram(data: TelegramAuthIn, request: Request, db: DB):
    enforce_limits(secret, "login", client_ip(request), f"tg:{data.id}")
    verify_telegram_payload(data)
    user = db.scalar(select(User).where(User.telegram_id == data.id))
    if user and not user.is_deleted:
        if not user.avatar_url and data.photo_url:
            user.avatar_url = data.photo_url
        return token(user, db)
    full_name = " ".join(part for part in [data.first_name.strip(), (data.last_name or "").strip()] if part)[:100]
    user = User(telegram_id=data.id, name=full_name or f"Участник {data.id}", avatar_url=data.photo_url)
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        # A parallel request created the same Telegram user first.
        db.rollback()
        user = db.scalar(select(User).where(User.telegram_id == data.id))
        if not user or user.is_deleted:
            raise HTTPException(409, "Повторите вход")
    return token(user, db)


@app.post("/api/users/me/telegram")
def link_telegram(data: TelegramAuthIn, db: DB, user: Current):
    verify_telegram_payload(data)
    existing = db.scalar(select(User).where(User.telegram_id == data.id, User.id != user.id))
    if existing:
        raise HTTPException(409, "Этот аккаунт Telegram уже привязан к другому пользователю")
    user.telegram_id = data.id
    if not user.avatar_url and data.photo_url:
        user.avatar_url = data.photo_url
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Этот аккаунт Telegram уже привязан к другому пользователю")
    return me_data(user)


@app.post("/api/auth/logout", status_code=204)
def logout(db: DB, user: Current, credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer)]):
    payload = jwt.decode(credentials.credentials, secret, algorithms=["HS256"], options={"require": ["jti"]})
    session_id = hashlib.sha256(str(payload["jti"]).encode()).hexdigest()
    db.execute(delete(AuthSession).where(AuthSession.id == session_id, AuthSession.user_id == user.id))
    db.commit()


@app.post("/api/auth/logout-all", status_code=204)
def logout_all(db: DB, user: Current):
    db.execute(delete(AuthSession).where(AuthSession.user_id == user.id))
    db.commit()


# ---------- Profile ----------


@app.get("/api/users/me")
def me(user: Current):
    return me_data(user)


@app.patch("/api/users/me")
def update_profile(data: Profile, db: DB, user: Current):
    name = data.name.strip()
    if not name:
        raise HTTPException(422, "Имя не может быть пустым")
    user.name = name
    user.avatar_url = str(data.avatar_url) if data.avatar_url else None
    db.commit()
    return user_data(user)


@app.delete("/api/users/me", status_code=204)
def delete_account(data: DeleteAccount, db: DB, user: Current):
    locked_user = db.scalar(select(User).where(User.id == user.id).with_for_update())
    if not locked_user or locked_user.is_deleted:
        raise HTTPException(401, "Аккаунт уже удалён")
    if locked_user.password_hash:
        if not data.password or not passwords.verify(data.password, locked_user.password_hash):
            raise HTTPException(401, "Неверный пароль")
    groups = db.scalars(
        select(Group)
        .join(Member, Member.group_id == Group.id)
        .where(Member.user_id == locked_user.id)
        .order_by(Group.id)
        .with_for_update(of=Group)
    ).all()
    for group in groups:
        others = list(
            db.scalars(
                select(User)
                .join(Member, Member.user_id == User.id)
                .where(Member.group_id == group.id, User.id != locked_user.id, User.is_deleted.is_(False))
                .order_by(User.id)
            ).all()
        )
        if not others:
            db.delete(group)
            continue
        if group.owner_id == locked_user.id:
            group.owner_id = others[0].id
        assignment_ids = select(Assignment.id).where(
            Assignment.group_id == group.id,
            (Assignment.giver_id == locked_user.id) | (Assignment.receiver_id == locked_user.id),
        )
        db.execute(delete(Message).where(Message.assignment_id.in_(assignment_ids)))
        db.execute(
            delete(Exclusion).where(
                Exclusion.group_id == group.id,
                (Exclusion.giver_id == locked_user.id) | (Exclusion.receiver_id == locked_user.id),
            )
        )
        if group.status == "open":
            # Before the draw the user simply leaves; after it they stay as an anonymous member
            # so the remaining pairs and the reveal keep working.
            db.execute(delete(Member).where(Member.group_id == group.id, Member.user_id == locked_user.id))
    db.flush()
    db.execute(delete(Wish).where(Wish.user_id == locked_user.id))
    db.execute(delete(Notification).where(Notification.user_id == locked_user.id))
    db.execute(delete(AuthSession).where(AuthSession.user_id == locked_user.id))
    locked_user.name = "Удалённый участник"
    locked_user.email = None
    locked_user.telegram_id = None
    locked_user.avatar_url = None
    locked_user.password_hash = None
    locked_user.is_deleted = True
    db.commit()


# ---------- Groups ----------


@app.post("/api/groups", status_code=201)
def create_group(data: GroupIn, db: DB, user: Current):
    title = data.title.strip()
    if not title:
        raise HTTPException(422, "Название не может быть пустым")
    group = Group(
        title=title,
        budget=data.budget,
        currency=data.currency,
        draw_date=data.draw_date,
        gift_date=data.gift_date,
        invite_code=secrets.token_urlsafe(9),
        owner_id=user.id,
        status="open",
    )
    db.add(group)
    db.flush()
    db.add(Member(group_id=group.id, user_id=user.id))
    db.commit()
    return group_data(group, user)


@app.get("/api/groups")
def groups(db: DB, user: Current):
    auto_draw_due_groups(db)
    rows = db.scalars(select(Group).join(Member, Member.group_id == Group.id).where(Member.user_id == user.id)).all()
    return [group_data(g, user) for g in rows]


@app.post("/api/groups/join")
def join_group(data: JoinIn, db: DB, user: Current):
    group = db.scalar(select(Group).where(Group.invite_code == data.code).with_for_update())
    if not group:
        raise HTTPException(404, "Код приглашения не найден")
    if group.status != "open":
        raise HTTPException(409, "Жеребьёвка уже проведена")
    if not db.scalar(select(Member.id).where(Member.group_id == group.id, Member.user_id == user.id)):
        db.add(Member(group_id=group.id, user_id=user.id))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
    return group_data(group, user)


@app.get("/api/groups/{group_id}")
def group_details(group_id: int, db: DB, user: Current):
    auto_draw_due_groups(db)
    group = member_group(db, group_id, user)
    users = db.scalars(select(User).join(Member, Member.user_id == User.id).where(Member.group_id == group_id)).all()
    wish_users = set(
        db.scalars(select(Wish.user_id).where(Wish.group_id == group_id, Wish.is_anti_wish.is_(False))).all()
    )
    return {
        **group_data(group, user),
        "members": [{**user_data(u), "has_wishlist": u.id in wish_users} for u in users],
    }


# ---------- Wishlist ----------


@app.get("/api/groups/{group_id}/wishlist")
def my_wishes(group_id: int, db: DB, user: Current):
    member_group(db, group_id, user)
    return [wish_data(w) for w in db.scalars(select(Wish).where(Wish.group_id == group_id, Wish.user_id == user.id)).all()]


@app.post("/api/groups/{group_id}/wishlist", status_code=201)
def add_wish(group_id: int, data: WishIn, db: DB, user: Current):
    member_group(db, group_id, user)
    title = data.title.strip()
    if not title:
        raise HTTPException(422, "Название не может быть пустым")
    comment = data.comment.strip() if data.comment is not None else None
    wish = Wish(
        group_id=group_id,
        user_id=user.id,
        title=title,
        comment=comment or None,
        link=str(data.link) if data.link else None,
        is_anti_wish=data.is_anti_wish,
    )
    db.add(wish)
    db.flush()
    notify_giver_if_drawn(db, group_id, user.id, f"add:{wish.id}")
    db.commit()
    return wish_data(wish)


@app.patch("/api/groups/{group_id}/wishlist/{wish_id}")
def update_wish(group_id: int, wish_id: int, data: WishIn, db: DB, user: Current):
    member_group(db, group_id, user)
    wish = db.scalar(select(Wish).where(Wish.id == wish_id, Wish.group_id == group_id, Wish.user_id == user.id))
    if not wish:
        raise HTTPException(404, "Пожелание не найдено")
    title = data.title.strip()
    if not title:
        raise HTTPException(422, "Название не может быть пустым")
    comment = data.comment.strip() if data.comment is not None else None
    wish.title = title
    wish.comment = comment or None
    wish.link = str(data.link) if data.link else None
    wish.is_anti_wish = data.is_anti_wish
    notify_giver_if_drawn(db, group_id, user.id, f"upd:{wish.id}:{secrets.token_hex(4)}")
    db.commit()
    return wish_data(wish)


@app.delete("/api/groups/{group_id}/wishlist/{wish_id}", status_code=204)
def delete_wish(group_id: int, wish_id: int, db: DB, user: Current):
    member_group(db, group_id, user)
    wish = db.scalar(select(Wish).where(Wish.id == wish_id, Wish.group_id == group_id, Wish.user_id == user.id))
    if not wish:
        raise HTTPException(404, "Пожелание не найдено")
    db.delete(wish)
    db.commit()


# ---------- Exclusions & draw ----------


@app.post("/api/groups/{group_id}/exclusions", status_code=201)
def add_exclusion(group_id: int, data: ExclusionIn, db: DB, user: Current):
    group = member_group(db, group_id, user, lock=True)
    owner_only(group, user)
    if group.status != "open":
        raise HTTPException(409, "Жеребьёвка уже проведена")
    ids = set(db.scalars(select(Member.user_id).where(Member.group_id == group_id)).all())
    if data.giver_id == data.receiver_id or not {data.giver_id, data.receiver_id} <= ids:
        raise HTTPException(422, "Выберите двух разных участников группы")
    pairs = [(data.giver_id, data.receiver_id)]
    if data.mutual:
        pairs.append((data.receiver_id, data.giver_id))
    for giver, receiver in pairs:
        exists = db.scalar(
            select(Exclusion.id).where(
                Exclusion.group_id == group_id, Exclusion.giver_id == giver, Exclusion.receiver_id == receiver
            )
        )
        if not exists:
            db.add(Exclusion(group_id=group_id, giver_id=giver, receiver_id=receiver))
    db.commit()
    return {"ok": True}


@app.get("/api/groups/{group_id}/exclusions")
def exclusions(group_id: int, db: DB, user: Current):
    group = member_group(db, group_id, user)
    owner_only(group, user)
    return [
        {"id": e.id, "giver_id": e.giver_id, "receiver_id": e.receiver_id}
        for e in db.scalars(select(Exclusion).where(Exclusion.group_id == group_id)).all()
    ]


@app.delete("/api/groups/{group_id}/exclusions/{exclusion_id}", status_code=204)
def delete_exclusion(group_id: int, exclusion_id: int, db: DB, user: Current):
    group = member_group(db, group_id, user, lock=True)
    owner_only(group, user)
    if group.status != "open":
        raise HTTPException(409, "Жеребьёвка уже проведена")
    exclusion = db.scalar(select(Exclusion).where(Exclusion.id == exclusion_id, Exclusion.group_id == group_id))
    if not exclusion:
        raise HTTPException(404, "Исключение не найдено")
    db.delete(exclusion)
    db.commit()


@app.post("/api/groups/{group_id}/draw")
def draw(group_id: int, db: DB, user: Current):
    group = member_group(db, group_id, user, lock=True)
    owner_only(group, user)
    if group.status != "open":
        raise HTTPException(409, "Жеребьёвка уже проведена")
    try:
        execute_draw_for_group(db, group)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(409, str(exc))
    db.commit()
    return {"status": "drawn"}


@app.get("/api/groups/{group_id}/my-target")
def my_target(group_id: int, db: DB, user: Current):
    group = member_group(db, group_id, user)
    a = db.scalar(select(Assignment).where(Assignment.group_id == group_id, Assignment.giver_id == user.id))
    if not a:
        raise HTTPException(404, "Получатель ещё не назначен")
    target = db.get(User, a.receiver_id)
    if not target:
        raise HTTPException(404, "Получатель не найден")
    wishes = db.scalars(select(Wish).where(Wish.group_id == group_id, Wish.user_id == target.id)).all()
    return {
        "recipient": user_data(target),
        "budget": group.budget,
        "currency": group.currency,
        "wishlist": [wish_data(w) for w in wishes],
        "bought": a.bought,
    }


# ---------- Anonymous chat ----------


def chat_assignment(db: Session, group_id: int, user: User, channel: str, lock: bool = False) -> Assignment:
    member_group(db, group_id, user, lock=lock)
    where = Assignment.giver_id == user.id if channel == "target" else Assignment.receiver_id == user.id
    assignment = db.scalar(select(Assignment).where(Assignment.group_id == group_id, where))
    if not assignment:
        raise HTTPException(404, "Чат пока недоступен")
    return assignment


@app.get("/api/groups/{group_id}/chat/{channel}")
def read_chat(group_id: int, channel: Literal["target", "santa"], db: DB, user: Current):
    assignment = chat_assignment(db, group_id, user, channel)
    messages = db.scalars(select(Message).where(Message.assignment_id == assignment.id).order_by(Message.id)).all()
    return [{"id": m.id, "sender_role": m.sender_role, "text": m.text, "created_at": m.created_at} for m in messages]


@app.post("/api/groups/{group_id}/chat/{channel}", status_code=201)
def send_chat(group_id: int, channel: Literal["target", "santa"], data: MessageIn, db: DB, user: Current):
    assignment = chat_assignment(db, group_id, user, channel, lock=True)
    text = data.text.strip()
    if not text:
        raise HTTPException(422, "Сообщение не может быть пустым")
    recipient_id = assignment.receiver_id if channel == "target" else assignment.giver_id
    recipient = db.get(User, recipient_id)
    if not recipient or recipient.is_deleted:
        raise HTTPException(409, "Собеседник удалил аккаунт")
    msg = Message(assignment_id=assignment.id, sender_role="santa" if channel == "target" else "recipient", text=text)
    db.add(msg)
    db.flush()
    db.add(
        Notification(
            user_id=recipient_id,
            group_id=group_id,
            kind="message",
            event_key=f"message:{msg.id}",
            available_at=datetime.now(timezone.utc),
        )
    )
    db.commit()
    return {"id": msg.id, "sender_role": msg.sender_role, "text": msg.text, "created_at": msg.created_at}


# ---------- Gift status, progress, reveal ----------


@app.get("/api/groups/{group_id}/status")
def my_status(group_id: int, db: DB, user: Current):
    member_group(db, group_id, user)
    outgoing = db.scalar(select(Assignment).where(Assignment.group_id == group_id, Assignment.giver_id == user.id))
    incoming = db.scalar(select(Assignment).where(Assignment.group_id == group_id, Assignment.receiver_id == user.id))
    if not outgoing or not incoming:
        raise HTTPException(404, "Жеребьёвка ещё не проведена")
    return {"bought": outgoing.bought, "received": incoming.received}


@app.patch("/api/groups/{group_id}/status")
def update_status(group_id: int, data: StatusIn, db: DB, user: Current):
    member_group(db, group_id, user)
    where = Assignment.giver_id == user.id if data.kind == "bought" else Assignment.receiver_id == user.id
    assignment = db.scalar(select(Assignment).where(Assignment.group_id == group_id, where))
    if not assignment:
        raise HTTPException(404, "Жеребьёвка ещё не проведена")
    setattr(assignment, data.kind, data.value)
    db.commit()
    return {"kind": data.kind, "value": data.value}


@app.get("/api/groups/{group_id}/progress")
def progress(group_id: int, db: DB, user: Current):
    group = member_group(db, group_id, user)
    owner_only(group, user)
    items = db.scalars(select(Assignment).where(Assignment.group_id == group_id)).all()
    return {"total": len(items), "bought": sum(a.bought for a in items), "received": sum(a.received for a in items)}


@app.post("/api/groups/{group_id}/reveal")
def reveal(group_id: int, db: DB, user: Current):
    group = member_group(db, group_id, user, lock=True)
    owner_only(group, user)
    if group.status != "drawn":
        raise HTTPException(409, "Сначала проведите жеребьёвку")
    if current_business_date() < group.gift_date:
        raise HTTPException(409, "Раскрытие доступно в день вручения")
    group.status = "revealed"
    db.commit()
    return {"status": "revealed"}


@app.get("/api/groups/{group_id}/reveal")
def revealed_pairs(group_id: int, db: DB, user: Current):
    group = member_group(db, group_id, user)
    if group.status != "revealed":
        raise HTTPException(403, "Пары ещё не раскрыты")
    assignments = db.scalars(select(Assignment).where(Assignment.group_id == group_id)).all()
    return [
        {"giver": user_data(db.get(User, a.giver_id)), "recipient": user_data(db.get(User, a.receiver_id))}
        for a in assignments
    ]
