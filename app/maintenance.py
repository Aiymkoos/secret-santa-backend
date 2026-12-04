"""Remove expired auth metadata and old delivered notifications."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete

from .db import SessionLocal
from .models import AuthSession, Notification, RateLimit


def cleanup():
    now = datetime.now(timezone.utc)
    delivered_cutoff = now - timedelta(days=30)
    with SessionLocal() as db:
        sessions = db.execute(delete(AuthSession).where(AuthSession.expires_at <= now)).rowcount
        limits = db.execute(delete(RateLimit).where(RateLimit.expires_at <= now)).rowcount
        notifications = db.execute(
            delete(Notification).where(Notification.sent_at.is_not(None), Notification.sent_at <= delivered_cutoff)
        ).rowcount
        db.commit()
    return sessions, limits, notifications


if __name__ == "__main__":
    sessions, limits, notifications = cleanup()
    print(f"Удалено истёкших сессий: {sessions}; записей ограничений: {limits}; старых уведомлений: {notifications}")
