"""Optional single-instance Telegram long-polling bot for opening the Mini App."""
import json
import logging
import time
import urllib.request
from urllib.parse import urlsplit

from . import config

log = logging.getLogger("telegram_bot")


def validate_settings():
    parsed = urlsplit(config.TELEGRAM_WEBAPP_URL)
    if not config.TELEGRAM_BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is required")
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.fragment:
        raise RuntimeError("TELEGRAM_WEBAPP_URL must be a public HTTPS URL")


def telegram_request(method, payload, timeout=40):
    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/{method}"
    request = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                     headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = json.load(response)
    if not body.get("ok"):
        raise RuntimeError("Telegram API request failed")
    return body.get("result")


def handle_update(update, send=telegram_request):
    message = update.get("message") or {}
    chat = message.get("chat") or {}
    text = message.get("text")
    if chat.get("type") != "private" or type(chat.get("id")) is not int or not isinstance(text, str):
        return
    command = text.split(maxsplit=1)[0].split("@", 1)[0] if text.strip() else ""
    if command not in ("/start", "/help"):
        return
    send("sendMessage", {
        "chat_id": chat["id"],
        "text": "🎄 Тайный Санта: откройте приложение, чтобы создать группу или присоединиться к обмену подарками.",
        "reply_markup": {"inline_keyboard": [[{"text": "🎁 Открыть приложение", "web_app": {"url": config.TELEGRAM_WEBAPP_URL}}]]},
    })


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
            # Never log request URLs: Telegram's token is part of the URL.
            log.warning("Telegram polling failed: %s", type(exc).__name__)
            time.sleep(5)


if __name__ == "__main__":
    main()
