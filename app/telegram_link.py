"""One-use Telegram linking codes; plaintext codes are never stored."""
import hashlib
import hmac
import secrets
import time

from fastapi import HTTPException
from sqlalchemy import delete, update
from sqlalchemy.exc import IntegrityError

from . import config
from .auth import rate_limit
from .db import SessionLocal
from .models import TelegramLinkCode, User


def code_digest(code: str) -> str:
    return hmac.new(config.JWT_SECRET.encode(), ('telegram-link:' + code).encode(), hashlib.sha256).hexdigest()


def issue_code(db, user):
    if user.telegram_id:
        raise HTTPException(409, 'telegram_already_linked')
    rate_limit(f'telegram-link-issue:{user.id}', limit=5, period=600)
    db.execute(delete(TelegramLinkCode).where((TelegramLinkCode.user_id == user.id) | (TelegramLinkCode.expires_at <= time.time())))
    code = secrets.token_urlsafe(18)
    db.add(TelegramLinkCode(digest=code_digest(code), user_id=user.id, expires_at=time.time() + 600))
    db.commit()
    return code


def redeem_code(code: str, telegram_id: int) -> bool:
    if not 10 <= len(code) <= 64 or not code.isascii():
        return False
    rate_limit(f'telegram-link-redeem:{telegram_id}', limit=10, period=600)
    with SessionLocal() as db:
        claimed = db.execute(delete(TelegramLinkCode).where(TelegramLinkCode.digest == code_digest(code), TelegramLinkCode.expires_at > time.time()).returning(TelegramLinkCode.user_id)).scalar_one_or_none()
        if claimed is None:
            db.rollback()
            return False
        try:
            linked = db.execute(update(User).where(User.id == claimed, User.is_deleted.is_(False), User.telegram_id.is_(None)).values(telegram_id=telegram_id).returning(User.id)).scalar_one_or_none()
            if linked is None:
                db.rollback()
                return False
            db.commit()
        except IntegrityError:
            db.rollback()
            return False
        return True
