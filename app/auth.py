import hashlib
import hmac
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from . import config
from .db import get_db
from .models import User

password_hasher = PasswordHash.recommended()
bearer = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def check_password(password: str, password_hash: str | None) -> bool:
    if not password_hash:
        return False
    return password_hasher.verify(password, password_hash)


def make_token(user: User) -> dict:
    now = datetime.now(timezone.utc)
    payload = {"sub": str(user.id), "iat": now, "exp": now + timedelta(hours=config.TOKEN_HOURS)}
    return {"access_token": jwt.encode(payload, config.JWT_SECRET, algorithm="HS256"), "token_type": "bearer"}


def get_current_user(
    db: Annotated[Session, Depends(get_db)],
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    if not creds:
        raise HTTPException(401, "Нужно войти в аккаунт")
    try:
        payload = jwt.decode(creds.credentials, config.JWT_SECRET, algorithms=["HS256"])
        user = db.get(User, int(payload["sub"]))
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise HTTPException(401, "Нужно войти в аккаунт")
    if not user or user.is_deleted:
        raise HTTPException(401, "Нужно войти в аккаунт")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def check_telegram_login(data: dict) -> None:
    """Проверка подписи Telegram Login Widget: https://core.telegram.org/widgets/login#checking-authorization"""
    if not config.TELEGRAM_BOT_TOKEN:
        raise HTTPException(503, "Вход через Telegram не настроен")
    if time.time() - data["auth_date"] > 86400:
        raise HTTPException(401, "Данные Telegram устарели, войдите заново")
    received_hash = data.pop("hash")
    check_string = "\n".join(f"{k}={v}" for k, v in sorted(data.items()) if v is not None)
    secret_key = hashlib.sha256(config.TELEGRAM_BOT_TOKEN.encode()).digest()
    expected = hmac.new(secret_key, check_string.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, received_hash):
        raise HTTPException(401, "Неверная подпись Telegram")


# Простой лимит попыток входа в памяти процесса. Для одного инстанса API этого хватает.
_attempts: dict[str, list[float]] = defaultdict(list)


def rate_limit(key: str, limit: int = 10, period: int = 600) -> None:
    now = time.time()
    recent = [t for t in _attempts[key] if now - t < period]
    if len(recent) >= limit:
        raise HTTPException(429, "Слишком много попыток, попробуйте позже")
    recent.append(now)
    _attempts[key] = recent
