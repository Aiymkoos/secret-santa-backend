"""Outbox worker for Email/Telegram notifications and scheduled auto-draws."""
import json
import logging
import os
import smtplib
import ssl
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from sqlalchemy import select

from .db import SessionLocal
from .models import Notification, User
from .services import auto_draw_due_groups

SUBJECTS = {
    "draw": "Тайный Санта: жеребьёвка состоялась",
    "message": "Тайный Санта: новое сообщение",
    "wishlist": "Тайный Санта: ваш получатель обновил вишлист",
    "reminder": "Тайный Санта: приближается день вручения",
}
AUTO_DRAW_INTERVAL_SECONDS = 60
log = logging.getLogger("santa.notifications")


def smtp_settings():
    host = os.getenv("SMTP_HOST", "").strip()
    sender = os.getenv("SMTP_FROM", "").strip()
    mode = os.getenv("SMTP_TLS_MODE", "starttls").lower()
    username = os.getenv("SMTP_USERNAME", "")
    password = os.getenv("SMTP_PASSWORD", "")
    if not host or not sender or mode not in ("starttls", "tls"):
        raise RuntimeError("Configure SMTP_HOST, SMTP_FROM and SMTP_TLS_MODE=starttls or tls")
    if bool(username) != bool(password):
        raise RuntimeError("SMTP_USERNAME and SMTP_PASSWORD must both be set or both be empty")
    port = int(os.getenv("SMTP_PORT", "465" if mode == "tls" else "587"))
    if not 1 <= port <= 65535:
        raise ValueError("SMTP_PORT must be between 1 and 65535")
    return host, sender, mode, username, password, port


def smtp_send(address: str, kind: str) -> None:
    host, sender, mode, username, password, port = smtp_settings()
    message = EmailMessage()
    message["From"] = sender
    message["To"] = address
    message["Subject"] = SUBJECTS[kind]
    message.set_content("Откройте приложение «Тайный Санта», чтобы посмотреть обновление.")
    context = ssl.create_default_context(cafile=os.getenv("SMTP_CA_FILE") or None)
    connection = (
        smtplib.SMTP_SSL(host, port, timeout=15, context=context)
        if mode == "tls"
        else smtplib.SMTP(host, port, timeout=15)
    )
    with connection as smtp:
        smtp.ehlo()
        if mode == "starttls":
            smtp.starttls(context=context)
            smtp.ehlo()
        if username:
            smtp.login(username, password)
        smtp.send_message(message)


def telegram_send(chat_id: int, kind: str) -> None:
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not bot_token:
        raise RuntimeError("Configure TELEGRAM_BOT_TOKEN")
    payload = json.dumps(
        {
            "chat_id": chat_id,
            "text": f"{SUBJECTS[kind]}. Откройте приложение «Тайный Санта», чтобы посмотреть обновление.",
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{bot_token}/sendMessage",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    if not body.get("ok"):
        raise RuntimeError("Telegram API rejected notification")


def deliver_one(send=None, send_tg=None) -> bool:
    """One transaction per delivery; SKIP LOCKED allows multiple PostgreSQL workers."""
    send = send or smtp_send
    send_tg = send_tg or telegram_send
    with SessionLocal() as db:
        now = datetime.now(timezone.utc)
        item = db.scalar(
            select(Notification)
            .where(Notification.sent_at.is_(None), Notification.available_at <= now)
            .order_by(Notification.available_at, Notification.id)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        if item is None:
            return False
        user = db.get(User, item.user_id)
        if user is None or user.is_deleted or (not user.email and not user.telegram_id):
            db.delete(item)
            db.commit()
            return True
        email_on = bool(os.getenv("SMTP_HOST", "").strip())
        telegram_on = bool(os.getenv("TELEGRAM_BOT_TOKEN", "").strip())
        try:
            delivered_any = False
            if user.email and email_on:
                send(user.email, item.kind)
                delivered_any = True
            if user.telegram_id and telegram_on:
                send_tg(user.telegram_id, item.kind)
                delivered_any = True
            if not delivered_any:
                # No configured channel matches this user; try whatever they have so the
                # failure is recorded and retried instead of silently dropped.
                if user.email:
                    send(user.email, item.kind)
                else:
                    send_tg(user.telegram_id, item.kind)
        except Exception as exc:
            item.attempts += 1
            item.last_error = type(exc).__name__[:300]
            item.available_at = now + timedelta(seconds=min(3600, 30 * (2 ** min(item.attempts, 7))))
            log.warning(
                "notification_id=%s kind=%s attempt=%s error=%s",
                item.id,
                item.kind,
                item.attempts,
                type(exc).__name__,
            )
        else:
            item.sent_at = now
            item.last_error = None
            log.info("notification_id=%s kind=%s delivered", item.id, item.kind)
        db.commit()
        return True


def main() -> None:
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
    if not os.getenv("SMTP_HOST", "").strip() and not os.getenv("TELEGRAM_BOT_TOKEN", "").strip():
        raise RuntimeError("Configure at least SMTP_HOST or TELEGRAM_BOT_TOKEN")
    if os.getenv("SMTP_HOST", "").strip():
        smtp_settings()
    next_draw_check = 0.0
    while True:
        if time.monotonic() >= next_draw_check:
            with SessionLocal() as db:
                drawn = auto_draw_due_groups(db)
            if drawn:
                log.info("auto_draw groups=%s", drawn)
            next_draw_check = time.monotonic() + AUTO_DRAW_INTERVAL_SECONDS
        if not deliver_one():
            time.sleep(5)


if __name__ == "__main__":
    main()
