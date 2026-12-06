"""Telegram-бот с long polling."""
import json
import logging
import time
import urllib.request
from urllib.parse import urlsplit

from sqlalchemy import select

from . import config
from .auth import rate_limit
from .db import SessionLocal
from .logic import notify
from .models import Assignment, Group, Member, User, Wish
from .telegram_link import redeem_code

log = logging.getLogger("telegram_bot")


def validate_settings():
    parsed = urlsplit(config.TELEGRAM_WEBAPP_URL)
    if not config.TELEGRAM_BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is required")
    if config.TELEGRAM_WEBAPP_URL and (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.fragment):
        raise RuntimeError("TELEGRAM_WEBAPP_URL must be a public HTTPS URL")


def telegram_request(method, payload, timeout=40):
    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/{method}"
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = json.load(response)
    if not body.get("ok"):
        raise RuntimeError("Telegram API request failed")
    return body.get("result")


def account_message(telegram_id, command, args):
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.telegram_id == telegram_id, User.is_deleted.is_(False)))
        if not user:
            return "Чтобы увидеть свои группы, войдите в приложение через Telegram или привяжите Telegram к аккаунту."
        if command == "/groups":
            groups = db.scalars(select(Group).join(Member, Member.group_id == Group.id)
                                .where(Member.user_id == user.id).order_by(Group.id).limit(21)).all()
            if not groups:
                return "Вы пока не состоите ни в одной группе. Создать группу или присоединиться можно в приложении."
            statuses = {"open": "набор участников", "drawn": "жеребьёвка проведена", "revealed": "пары раскрыты"}
            lines = ["🎁 Ваши группы:"]
            for group in groups[:20]:
                lines.append(f"#{group.id} • {group.title}\n  {statuses.get(group.status, group.status)}; вручение {group.gift_date:%d.%m.%Y}")
            if len(groups) > 20:
                lines.append("Показаны первые 20 групп; остальные доступны в приложении.")
            lines.append("\nЧтобы узнать своего получателя: /recipient НОМЕР_ГРУППЫ")
            return "\n".join(lines)[:4000]
        if len(args) != 1 or not args[0].isascii() or not args[0].isdigit() or len(args[0]) > 9:
            return "Укажите номер группы: /recipient 123. Список групп — /groups."
        group_id = int(args[0])
        group = db.scalar(select(Group).join(Member, Member.group_id == Group.id)
                          .where(Group.id == group_id, Member.user_id == user.id))
        if not group:
            return "Группа не найдена среди ваших групп. Список — /groups."
        pair = db.scalar(select(Assignment).where(Assignment.group_id == group.id, Assignment.giver_id == user.id))
        if not pair:
            return "В этой группе жеребьёвка ещё не проведена."
        recipient = db.get(User, pair.receiver_id)
        if not recipient or recipient.is_deleted:
            return "Аккаунт получателя недоступен. Обратитесь к организатору."
        wishes = db.scalars(select(Wish).where(Wish.group_id == group.id, Wish.user_id == recipient.id)
                            .order_by(Wish.id).limit(11)).all()
        lines = [f"🎁 Группа: {group.title}", f"Ваш получатель: {recipient.name}",
                 f"Бюджет: {group.budget} {group.currency}"]
        for wish in wishes[:10]:
            lines.append(("🚫 Не дарить: " if wish.is_anti_wish else "• ") + wish.title)
        if len(wishes) > 10:
            lines.append("Остальные пожелания доступны в приложении.")
        elif not wishes:
            lines.append("Получатель пока не добавил пожелания.")
        return "\n".join(lines)[:4000]


def queue_test_notification(telegram_id):
    rate_limit(f"test-notification:{telegram_id}", limit=3, period=600)
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.telegram_id == telegram_id, User.is_deleted.is_(False)))
        if not user:
            return False
        notify(db, user.id, "test")
        db.commit()
        return True


def handle_update(update, send=telegram_request, queue_test=queue_test_notification):
    message = update.get("message") or {}
    chat = message.get("chat") or {}
    text = message.get("text")
    if chat.get("type") != "private" or type(chat.get("id")) is not int or not isinstance(text, str):
        return
    parts = text.split()
    command = parts[0].split("@", 1)[0] if parts else ""
    if command not in ("/start", "/help", "/groups", "/recipient", "/test_notification", "/link"):
        return
    if command == "/link":
        sender = message.get("from") or {}
        if type(sender.get("id")) is not int or sender["id"] != chat["id"]:
            return
        try:
            linked = len(parts) == 2 and redeem_code(parts[1], sender["id"])
        except Exception as exc:
            log.warning("Telegram linking failed: %s", type(exc).__name__)
            linked = False
        text = "Аккаунт подключён. Теперь вы можете получать уведомления и использовать /groups." if linked else "Не удалось подключить аккаунт. Получите новый код в приложении и попробуйте ещё раз."
        send("sendMessage", {"chat_id": chat["id"], "text": text})
        return
    if command == "/test_notification":
        sender = message.get("from") or {}
        if type(sender.get("id")) is not int or sender["id"] != chat["id"]:
            return
        try:
            queued = queue_test(chat["id"])
            text = "Тестовое уведомление в очереди. Оно придёт отдельным сообщением." if queued else "Сначала подключите Telegram в настройках приложения."
            send("sendMessage", {"chat_id": chat["id"], "text": text})
        except Exception as exc:
            log.warning("Notification test failed: %s", type(exc).__name__)
            send("sendMessage", {"chat_id": chat["id"], "text": "Не удалось отправить тестовое уведомление."})
        return
    if command in ("/groups", "/recipient"):
        sender = message.get("from") or {}
        if type(sender.get("id")) is not int or sender["id"] != chat["id"]:
            return
        try:
            response = account_message(sender["id"], command, parts[1:])
        except Exception as exc:
            log.warning("Account lookup failed: %s", type(exc).__name__)
            response = "Не удалось загрузить данные. Попробуйте позже."
        send("sendMessage", {"chat_id": chat["id"], "text": response})
        return
    payload = {
        "chat_id": chat["id"],
        "text": "🎄 Тайный Санта: откройте приложение, чтобы создать группу или присоединиться к обмену подарками.",
    }
    if config.TELEGRAM_WEBAPP_URL:
        payload["reply_markup"] = {"inline_keyboard": [[{"text": "🎁 Открыть приложение", "web_app": {"url": config.TELEGRAM_WEBAPP_URL}}]]}
    else:
        payload["text"] = "🎄 Привет! Это бот проекта «Тайный Санта». Приложение для обмена подарками пока готовится к запуску."
    payload["text"] += "\n\n/groups — мои группы\n/recipient НОМЕР — мой получатель\n/help — помощь"
    send("sendMessage", payload)


def main():
    logging.basicConfig(level=logging.INFO)
    validate_settings()
    offset = None
    while True:
        try:
            request = {"timeout": 25, "allowed_updates": ["message"]}
            if offset is not None:
                request["offset"] = offset
            updates = telegram_request("getUpdates", request)
            for update in updates:
                handle_update(update)
                offset = update["update_id"] + 1
        except Exception as exc:
            # В URL Telegram API есть токен, поэтому саму ошибку не логируем.
            log.warning("Telegram polling failed: %s", type(exc).__name__)
            time.sleep(5)


if __name__ == "__main__":
    main()
