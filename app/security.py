"""Database-backed fixed-window limits shared by all API processes."""
import hashlib
import hmac
import time
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from .db import SessionLocal, engine
from .models import RateLimit


def _timestamp() -> int:
    return int(time.time())


def enforce_limits(secret: str, scope: str, ip: str, subject: str | None = None) -> None:
    now = _timestamp()
    rules = [(scope + ":ip:" + ip, 10 if scope == "register" else 30, 3600 if scope == "register" else 900)]
    if scope == "login" and subject:
        rules.append((scope + ":pair:" + ip + ":" + subject, 5, 900))
    if engine.dialect.name == "postgresql":
        insert = pg_insert
    elif engine.dialect.name == "sqlite":
        insert = sqlite_insert
    else:
        raise RuntimeError("Authentication rate limits require PostgreSQL or SQLite")
    exceeded = []
    with SessionLocal() as db:
        for label, limit, window in rules:
            bucket = now // window
            raw = f"{label}:{bucket}".encode("utf-8")
            key = hmac.new(secret.encode("utf-8"), raw, hashlib.sha256).hexdigest()
            end = (bucket + 1) * window
            stmt = insert(RateLimit).values(key=key, count=1, expires_at=datetime.fromtimestamp(end, timezone.utc))
            stmt = stmt.on_conflict_do_update(
                index_elements=[RateLimit.key],
                set_={"count": RateLimit.count + 1},
            ).returning(RateLimit.count)
            count = db.scalar(stmt)
            if count > limit:
                exceeded.append(end - now)
        db.commit()
    if exceeded:
        raise HTTPException(429, "Слишком много попыток. Повторите позже.", headers={"Retry-After": str(max(exceeded))})
