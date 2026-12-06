from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone

from sqlalchemy import delete, or_, select, update
from sqlalchemy.exc import IntegrityError

from ..auth import CurrentUser, check_password, check_telegram_login, check_telegram_miniapp
from ..i18n import t
from ..models import Assignment, DeliveryAddress, Exclusion, GiftPool, Group, Member, Message, Notification, PoolContribution, TelegramLinkCode, User, Wish
from ..schemas import DeleteAccountIn, NotificationPreferencesIn, ProfileIn, TelegramIn, TelegramMiniAppIn
from ..telegram_link import issue_code
from .deps import DB

router = APIRouter(prefix="/api/users", tags=["users"])


def public_user(u: User) -> dict:
    return {"id": u.id, "name": u.name, "avatar_url": u.avatar_url}


def my_profile(u: User) -> dict:
    return {**public_user(u), "email": u.email, "telegram_id": u.telegram_id, "language": u.language}


@router.get("/me")
def get_me(user: CurrentUser):
    return my_profile(user)


@router.patch("/me")
def update_me(data: ProfileIn, db: DB, user: CurrentUser):
    user.name = data.name.strip()
    user.avatar_url = str(data.avatar_url) if data.avatar_url else None
    if data.language:
        user.language = data.language
    db.commit()
    return my_profile(user)


@router.get("/me/notification-settings")
def get_notification_settings(user: CurrentUser):
    return {**NotificationPreferencesIn().model_dump(), **(user.notification_preferences or {})}


@router.put("/me/notification-settings")
def save_notification_settings(data: NotificationPreferencesIn, db: DB, user: CurrentUser):
    user.notification_preferences = data.model_dump()
    db.commit()
    return user.notification_preferences


@router.get("/me/notifications")
def my_notifications(db: DB, user: CurrentUser):
    rows = db.scalars(select(Notification).where(Notification.user_id == user.id, Notification.send_after <= datetime.now(timezone.utc)).order_by(Notification.id.desc()).limit(100))
    return [{"id": n.id, "kind": n.kind, "text": t(f"notify_{n.kind}", user.language), "when": n.send_after, "sent": n.sent_at is not None} for n in rows]


@router.post("/me/telegram-link-code")
def telegram_link_code(db: DB, user: CurrentUser):
    return {"code": issue_code(db, user), "expires_in": 600}


@router.post("/me/telegram")
def link_telegram(data: TelegramIn, db: DB, user: CurrentUser):
    check_telegram_login(data.model_dump())
    if db.scalar(select(User.id).where(User.telegram_id == data.id, User.id != user.id)):
        raise HTTPException(409, "telegram_taken")
    user.telegram_id = data.id
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if db.scalar(select(User.id).where(User.telegram_id == data.id, User.id != user.id)):
            raise HTTPException(409, "telegram_taken")
        raise
    return my_profile(user)


@router.post("/me/telegram-miniapp")
def link_telegram_miniapp(data: TelegramMiniAppIn, db: DB, user: CurrentUser):
    verified = check_telegram_miniapp(data.init_data)
    if db.scalar(select(User.id).where(User.telegram_id == verified["id"], User.id != user.id)):
        raise HTTPException(409, "telegram_taken")
    user.telegram_id = verified["id"]
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "telegram_taken")
    return my_profile(user)


@router.delete("/me", status_code=204)
def delete_me(data: DeleteAccountIn, db: DB, user: CurrentUser):
    """Удаление аккаунта: личные данные стираются, а в уже разыгранных группах
    остаётся безымянный участник, чтобы у остальных не сломались пары."""
    if user.password_hash and not check_password(data.password or "", user.password_hash):
        raise HTTPException(401, "wrong_password")

    groups = db.scalars(select(Group).join(Member, Member.group_id == Group.id).where(Member.user_id == user.id).order_by(Group.id).with_for_update(of=Group)).all()
    for group in groups:
        others = db.scalars(
            select(User.id)
            .join(Member, Member.user_id == User.id)
            .where(Member.group_id == group.id, User.id != user.id, User.is_deleted.is_(False))
            .order_by(User.id)
        ).all()
        if not others:
            db.delete(group)
            continue
        if group.owner_id == user.id:
            group.owner_id = others[0]

        my_pairs = select(Assignment.id).where(
            Assignment.group_id == group.id, or_(Assignment.giver_id == user.id, Assignment.receiver_id == user.id)
        )
        # В чужих складчинах убираем только взнос этого участника.
        db.execute(delete(GiftPool).where(GiftPool.assignment_id.in_(my_pairs)))
        db.execute(delete(PoolContribution).where(PoolContribution.user_id == user.id))
        db.execute(delete(Message).where(Message.assignment_id.in_(my_pairs)))
        db.execute(
            delete(Exclusion).where(
                Exclusion.group_id == group.id, or_(Exclusion.giver_id == user.id, Exclusion.receiver_id == user.id)
            )
        )
        if group.status == "open":
            db.execute(delete(Member).where(Member.group_id == group.id, Member.user_id == user.id))
        else:
            db.execute(update(Member).where(Member.group_id == group.id, Member.user_id == user.id).values(sizes=None, interests=None))

    db.flush()
    db.execute(delete(Wish).where(Wish.user_id == user.id))
    db.execute(delete(DeliveryAddress).where(DeliveryAddress.user_id == user.id))
    db.execute(delete(TelegramLinkCode).where(TelegramLinkCode.user_id == user.id))
    db.execute(delete(Notification).where(Notification.user_id == user.id))
    user.name = "Удалённый участник"
    user.email = user.telegram_id = user.avatar_url = user.password_hash = None
    user.is_deleted = True
    db.commit()
