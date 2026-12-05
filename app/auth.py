import hashlib
import hmac
import json
import re
import time
from datetime import datetime, timedelta, timezone
from typing import Annotated
from urllib.parse import parse_qsl

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from . import config
from .db import get_db, rate_engine
from .models import RateLimit, User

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
        raise HTTPException(401, "auth_required")
    try:
        payload = jwt.decode(creds.credentials, config.JWT_SECRET, algorithms=["HS256"])
        user = db.get(User, int(payload["sub"]))
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise HTTPException(401, "auth_required")
    if not user or user.is_deleted:
        raise HTTPException(401, "auth_required")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def check_telegram_login(data: dict) -> None:
    """Проверка подписи Telegram Login Widget: https://core.telegram.org/widgets/login#checking-authorization"""
    if not config.TELEGRAM_BOT_TOKEN:
        raise HTTPException(503, "telegram_not_configured")
    received_hash = data.get("hash")
    if not isinstance(received_hash, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", received_hash):
        raise HTTPException(401, "telegram_bad_signature")
    check_string = "\n".join(f"{k}={v}" for k, v in sorted(data.items()) if k != "hash" and v is not None)
    secret_key = hashlib.sha256(config.TELEGRAM_BOT_TOKEN.encode()).digest()
    expected = hmac.new(secret_key, check_string.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, received_hash.lower()):
        raise HTTPException(401, "telegram_bad_signature")
    now = time.time()
    if data["auth_date"] > now + 30 or now - data["auth_date"] > 86400:
        raise HTTPException(401, "telegram_expired")


def check_telegram_miniapp(init_data: str) -> dict:
    """Проверяет initData и возвращает подписанные данные пользователя."""
    if not config.TELEGRAM_BOT_TOKEN:
        raise HTTPException(503, "telegram_not_configured")
    try:
        pairs = parse_qsl(
            init_data, keep_blank_values=True, strict_parsing=True,
            max_num_fields=50, encoding="utf-8", errors="strict",
        )
        fields = dict(pairs)
        if len(fields) != len(pairs):
            raise ValueError("duplicate field")
        received_hash = fields.pop("hash")
        if not re.fullmatch(r"[0-9a-fA-F]{64}", received_hash):
            raise ValueError("bad hash")
        check_string = "\n".join(f"{key}={value}" for key, value in sorted(fields.items()))
        secret = hmac.new(b"WebAppData", config.TELEGRAM_BOT_TOKEN.encode(), hashlib.sha256).digest()
        expected = hmac.new(secret, check_string.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, received_hash.lower()):
            raise ValueError("bad signature")
        auth_date = int(fields["auth_date"])
        now = time.time()
        if auth_date > now + 30 or now - auth_date > 300:
            raise HTTPException(401, "telegram_expired")
        data = json.loads(fields["user"])
        if not isinstance(data, dict) or type(data.get("id")) is not int or not 0 < data["id"] < 2**52:
            raise ValueError("invalid user")
        first_name = data.get("first_name")
        if data.get("is_bot") or not isinstance(first_name, str) or not first_name.strip() or len(first_name) > 100:
            raise ValueError("invalid name")
        if data.get("last_name") is not None and (not isinstance(data["last_name"], str) or len(data["last_name"]) > 100):
            raise ValueError("invalid surname")
        if data.get("photo_url") is not None and (not isinstance(data["photo_url"], str) or len(data["photo_url"]) > 2048):
            raise ValueError("invalid photo")
        return data
    except (ValueError, KeyError, TypeError, UnicodeError):
        raise HTTPException(401, "telegram_bad_signature")


def rate_limit(key: str, limit: int = 10, period: int = 600) -> None:
    """Общий для процессов лимит; попытка сохраняется отдельно от запроса."""
    digest = hmac.new(config.JWT_SECRET.encode(), key.encode(), hashlib.sha256).hexdigest()
    table = RateLimit.__table__
    insert = sqlite_insert if rate_engine.dialect.name == "sqlite" else pg_insert
    limited = False
    with rate_engine.connect() as conn:
        try:
            if rate_engine.dialect.name == "sqlite":
                conn.exec_driver_sql("BEGIN IMMEDIATE")
            else:
                conn.begin()
            # Очистка может удалить строку между INSERT и блокировкой в PostgreSQL.
            while True:
                new_row = insert(table).values(key=digest, attempts=[], expires_at=0)
                conn.execute(new_row.on_conflict_do_nothing(index_elements=[table.c.key]))
                row = conn.execute(
                    select(table.c.attempts).where(table.c.key == digest).with_for_update()
                ).first()
                if row is not None:
                    break
            now = time.time()
            recent = [t for t in row.attempts if now - t < period]
            limited = len(recent) >= limit
            if not limited:
                recent.append(now)
                conn.execute(update(table).where(table.c.key == digest).values(attempts=recent, expires_at=now + period))
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    if limited:
        raise HTTPException(429, "too_many_attempts")
