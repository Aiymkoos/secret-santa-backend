from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..auth import check_password, check_telegram_login, check_telegram_miniapp, hash_password, make_token, rate_limit
from ..models import User
from ..schemas import LoginIn, RegisterIn, TelegramIn, TelegramMiniAppIn
from .deps import DB

router = APIRouter(prefix="/api/auth", tags=["auth"])


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.post("/register", status_code=201)
def register(data: RegisterIn, request: Request, db: DB):
    rate_limit("register:" + client_ip(request), limit=20, period=3600)
    user = User(
        email=data.email.lower(),
        name=data.name.strip(),
        password_hash=hash_password(data.password),
        language=data.language,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "email_taken")
    return make_token(user)


@router.post("/login")
def login(data: LoginIn, request: Request, db: DB):
    email = data.email.lower()
    rate_limit(f"login:{client_ip(request)}:{email}", limit=5, period=900)
    user = db.scalar(select(User).where(User.email == email, User.is_deleted.is_(False)))
    if not user or not check_password(data.password, user.password_hash):
        raise HTTPException(401, "bad_credentials")
    return make_token(user)


@router.post("/telegram")
def login_telegram(data: TelegramIn, request: Request, db: DB):
    rate_limit("tg:" + client_ip(request), limit=30, period=900)
    check_telegram_login(data.model_dump())

    user = db.scalar(select(User).where(User.telegram_id == data.id))
    if not user:
        name = " ".join(filter(None, [data.first_name, data.last_name])).strip() or f"Участник {data.id}"
        avatar = data.photo_url if data.photo_url and data.photo_url.startswith("https://") else None
        user = User(telegram_id=data.id, name=name[:100], avatar_url=avatar)
        db.add(user)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            user = db.scalar(select(User).where(User.telegram_id == data.id))
            if not user:
                raise
    if user.is_deleted:
        raise HTTPException(401, "auth_required")
    return make_token(user)


@router.post("/telegram-miniapp")
def login_telegram_miniapp(data: TelegramMiniAppIn, request: Request, db: DB):
    rate_limit("tg-miniapp:" + client_ip(request), limit=30, period=900)
    verified = check_telegram_miniapp(data.init_data)
    user = db.scalar(select(User).where(User.telegram_id == verified["id"]))
    if not user:
        name = " ".join(filter(None, [verified["first_name"], verified.get("last_name")])).strip()
        photo = verified.get("photo_url")
        user = User(telegram_id=verified["id"], name=name[:100], avatar_url=photo if photo and photo.startswith("https://") else None)
        db.add(user)
        try:
            db.commit()
        except IntegrityError:
            # Другой запрос мог создать пользователя, пока мы проверяли Telegram ID.
            db.rollback()
            user = db.scalar(select(User).where(User.telegram_id == verified["id"]))
            if not user:
                raise
    if user.is_deleted:
        raise HTTPException(401, "auth_required")
    return make_token(user)
