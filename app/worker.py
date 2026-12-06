"""Фоновый процесс: жеребьёвка по дате и рассылка уведомлений (почта и Telegram).

Запуск: python -m app.worker
"""
import json
import logging
import smtplib
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from sqlalchemy import delete, select

from . import config
from .db import SessionLocal
from .i18n import t
from .logic import auto_draw
from .models import Notification, RateLimit, User

log = logging.getLogger("worker")


def send_email(to: str, subject: str, text: str) -> None:
    msg = EmailMessage()
    msg["From"] = config.SMTP_FROM
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(text)
    with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=15) as smtp:
        smtp.starttls()
        if config.SMTP_USER:
            smtp.login(config.SMTP_USER, config.SMTP_PASSWORD)
        smtp.send_message(msg)


def send_telegram(chat_id: int, text: str) -> None:
    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage"
    body = json.dumps({"chat_id": chat_id, "text": text}).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        if not json.load(resp).get("ok"):
            raise RuntimeError("Telegram не принял сообщение")


def deliver(user: User, notification: Notification, now: datetime, email_sender=send_email, tg_sender=send_telegram) -> None:
    """Повторно отправляем только по тем каналам, где была ошибка."""
    setting = {"message": "chat", "wishlist": "chat", "pool_invite": "status"}.get(notification.kind, notification.kind)
    if (user.notification_preferences or {}).get(setting, True) is False:
        return
    text = t(f"notify_{notification.kind}", user.language)
    available = False
    errors = []
    if user.telegram_id and config.TELEGRAM_BOT_TOKEN:
        available = True
        if notification.telegram_sent_at is None:
            try:
                tg_sender(user.telegram_id, text)
                notification.telegram_sent_at = now
            except Exception as exc:
                errors.append(f"telegram:{type(exc).__name__}")
    if user.email and config.SMTP_HOST:
        available = True
        if notification.email_sent_at is None:
            try:
                email_sender(user.email, t("notify_subject", user.language), text)
                notification.email_sent_at = now
            except Exception as exc:
                errors.append(f"email:{type(exc).__name__}")
    if not available:
        raise RuntimeError("no_configured_channel")
    if errors:
        raise RuntimeError(", ".join(errors))


def process_queue(email_sender=send_email, tg_sender=send_telegram) -> int:
    """Отправляет всё, что пора отправить. Неудачные попытки повторяются позже (до 5 раз)."""
    now = datetime.now(timezone.utc)
    done = 0
    with SessionLocal() as db:
        due = db.scalars(
            select(Notification)
            .where(Notification.sent_at.is_(None), Notification.send_after <= now, Notification.attempts < 5)
            .order_by(Notification.id)
            .limit(50)
            .with_for_update(skip_locked=True)
        ).all()
        for n in due:
            user = db.get(User, n.user_id)
            try:
                deliver(user, n, now, email_sender, tg_sender)
                n.sent_at = now
                done += 1
            except Exception as e:
                n.attempts += 1
                n.send_after = now + timedelta(minutes=2 ** n.attempts)
                log.warning("уведомление %s не отправлено: %s", n.id, type(e).__name__)
        db.commit()
    return done


def cleanup() -> None:
    month_ago = datetime.now(timezone.utc) - timedelta(days=30)
    with SessionLocal() as db:
        db.execute(delete(Notification).where(Notification.sent_at < month_ago))
        db.commit()
    try:
        with SessionLocal() as db:
            db.execute(delete(RateLimit).where(RateLimit.expires_at <= time.time()))
            db.commit()
    except Exception as exc:
        log.warning("Не удалось очистить лимиты: %s", type(exc).__name__)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    last_draw_check = last_cleanup = 0.0
    while True:
        if time.time() - last_draw_check > 60:
            with SessionLocal() as db:
                if count := auto_draw(db):
                    log.info("автожеребьёвка: %s групп", count)
            last_draw_check = time.time()
        if time.time() - last_cleanup > 3600:
            cleanup()
            last_cleanup = time.time()
        process_queue()
        time.sleep(5)


if __name__ == "__main__":
    main()
