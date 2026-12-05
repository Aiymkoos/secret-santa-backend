import hashlib
import hmac
import json
import re
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Annotated
from urllib.parse import parse_qsl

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
    if time.time() - data["auth_date"] > 86400:
        raise HTTPException(401, "telegram_expired")
    received_hash = data.pop("hash")
    check_string = "\n".join(f"{k}={v}" for k, v in sorted(data.items()) if v is not None)
    secret_key = hashlib.sha256(config.TELEGRAM_BOT_TOKEN.encode()).digest()
    expected = hmac.new(secret_key, check_string.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, received_hash):
        raise HTTPException(401, "telegram_bad_signature")


def check_telegram_miniapp(init_data: str) -> dict:
    """Verify Telegram WebApp.initData on the server, then return signed user data."""
    if not config.TELEGRAM_BOT_TOKEN:
        raise HTTPException(503, "telegram_not_configured")
    try:
        pairs = parse_qsl(init_data, keep_blank_values=True, strict_parsing=True, max_num_fields=50, encoding="utf-8", errors="strict")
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
        if data.get("is_bot") or not isinstance(data.get("first_name"), str) or not data["first_name"].strip() or len(data["first_name"]) > 100:
            raise ValueError("invalid name")
        if data.get("last_name") is not None and (not isinstance(data["last_name"], str) or len(data["last_name"]) > 100):
            raise ValueError("invalid surname")
        if data.get("photo_url") is not None and (not isinstance(data["photo_url"], str) or len(data["photo_url"]) > 2048):
            raise ValueError("invalid photo")
        return data
    except (ValueError, KeyError, TypeError, UnicodeError):
        raise HTTPException(401, "telegram_bad_signature")


# Простой лимит попыток входа в памяти процесса. Для одного инстанса API этого хватает.
_attempts: dict[str, list[float]] = defaultdict(list)


def rate_limit(key: str, limit: int = 10, period: int = 600) -> None:
    now = time.time()
    recent = [t for t in _attempts[key] if now - t < period]
    if len(recent) >= limit:
        raise HTTPException(429, "too_many_attempts")
    recent.append(now)
    _attempts[key] = recent
