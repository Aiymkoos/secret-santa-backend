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
from .logic import auto_draw
from .models import Notification, User

log = logging.getLogger("worker")

TEXTS = {
    "draw": "🎄 Жеребьёвка прошла! Загляните в приложение — там ваш получатель.",
    "message": "✉️ Новое сообщение в анонимном чате.",
    "wishlist": "🎁 Ваш получатель обновил вишлист.",
    "reminder": "⏰ Завтра день вручения подарков!",
}


def send_email(to: str, kind: str) -> None:
    msg = EmailMessage()
    msg["From"] = config.SMTP_FROM
    msg["To"] = to
    msg["Subject"] = "Тайный Санта"
    msg.set_content(TEXTS[kind])
    with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=15) as smtp:
        smtp.starttls()
        if config.SMTP_USER:
            smtp.login(config.SMTP_USER, config.SMTP_PASSWORD)
        smtp.send_message(msg)


def send_telegram(chat_id: int, kind: str) -> None:
    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage"
    body = json.dumps({"chat_id": chat_id, "text": TEXTS[kind]}).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        if not json.load(resp).get("ok"):
            raise RuntimeError("Telegram не принял сообщение")


def deliver(user: User, kind: str, email_sender=send_email, tg_sender=send_telegram) -> None:
    sent = False
    if user.telegram_id and config.TELEGRAM_BOT_TOKEN:
        tg_sender(user.telegram_id, kind)
        sent = True
    if user.email and config.SMTP_HOST:
        email_sender(user.email, kind)
        sent = True
    if not sent:
        raise RuntimeError("нет настроенного канала для этого пользователя")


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
                deliver(user, n.kind, email_sender, tg_sender)
                n.sent_at = now
                done += 1
            except Exception as e:
                n.attempts += 1
                n.send_after = now + timedelta(minutes=2 ** n.attempts)
                log.warning("уведомление %s не отправлено: %s", n.id, e)
        db.commit()
    return done


def cleanup() -> None:
    month_ago = datetime.now(timezone.utc) - timedelta(days=30)
    with SessionLocal() as db:
        db.execute(delete(Notification).where(Notification.sent_at < month_ago))
        db.commit()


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
