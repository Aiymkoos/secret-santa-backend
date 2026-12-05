import hashlib
import hmac
import json
import time
from datetime import timedelta
from urllib.parse import parse_qs, urlencode, urlsplit

from app import bot, config
from app.logic import today

BOT_TOKEN = "123456789:test-secret-for-telegram"


def init_data(user=None, auth_date=None, extra=None):
    fields = {"auth_date": str(int(time.time()) if auth_date is None else auth_date),
              "user": json.dumps(user or {"id": 123456, "first_name": "Айым"}, ensure_ascii=False, separators=(",", ":")),
              "query_id": "AAE-123"}
    fields.update(extra or {})
    check = "\n".join(f"{key}={value}" for key, value in sorted(fields.items()))
    secret = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
    fields["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(fields)


def signup(client, name):
    response = client.post("/api/auth/register", json={"email": f"{name}@example.com", "password": "password123", "name": name})
    assert response.status_code == 201, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def test_signed_miniapp_auth_and_existing_telegram_account(client, monkeypatch):
    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", BOT_TOKEN)
    payload = init_data(extra={"signature": "also-included-in-hmac"})
    response = client.post("/api/auth/telegram-miniapp", json={"init_data": payload})
    assert response.status_code == 200, response.text
    headers = {"Authorization": "Bearer " + response.json()["access_token"]}
    profile = client.get("/api/users/me", headers=headers).json()
    assert profile["telegram_id"] == 123456 and profile["name"] == "Айым"
    second = client.post("/api/auth/telegram-miniapp", json={"init_data": payload})
    second_headers = {"Authorization": "Bearer " + second.json()["access_token"]}
    assert client.get("/api/users/me", headers=second_headers).json()["id"] == profile["id"]


def test_miniapp_rejects_tampering_replay_age_duplicates_and_bad_user(client, monkeypatch):
    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", BOT_TOKEN)
    good = init_data()
    assert client.post("/api/auth/telegram-miniapp", json={"init_data": good.replace("123456", "123457")}).status_code == 401
    assert client.post("/api/auth/telegram-miniapp", json={"init_data": good + "&auth_date=1"}).status_code == 401
    assert client.post("/api/auth/telegram-miniapp", json={"init_data": init_data(auth_date=int(time.time()) - 301)}).status_code == 401
    assert client.post("/api/auth/telegram-miniapp", json={"init_data": init_data(auth_date=int(time.time()) + 31)}).status_code == 401
    assert client.post("/api/auth/telegram-miniapp", json={"init_data": init_data(user={"id": True, "first_name": "X"})}).status_code == 401
    assert client.post("/api/auth/telegram-miniapp", json={"init_data": "user=oops&hash=bad"}).status_code == 401
    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", "")
    assert client.post("/api/auth/telegram-miniapp", json={"init_data": good}).status_code == 503


def test_link_miniapp_to_existing_email_account(client, monkeypatch):
    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", BOT_TOKEN)
    first, second = signup(client, "link1"), signup(client, "link2")
    first_id = client.get("/api/users/me", headers=first).json()["id"]
    payload = {"init_data": init_data()}
    assert client.post("/api/users/me/telegram-miniapp", headers=first, json=payload).status_code == 200
    assert client.post("/api/users/me/telegram-miniapp", headers=second, json=payload).status_code == 409
    response = client.post("/api/auth/telegram-miniapp", json=payload)
    headers = {"Authorization": "Bearer " + response.json()["access_token"]}
    assert client.get("/api/users/me", headers=headers).json()["id"] == first_id


def test_search_links_for_wishes_and_ideas_keep_access_rules(client, monkeypatch):
    from app import ai
    people = [signup(client, f"mkt{i}") for i in range(4)]
    ids = [client.get("/api/users/me", headers=h).json()["id"] for h in people]
    group = client.post("/api/groups", headers=people[0], json={"title": "Test", "budget": 5000,
        "draw_date": str(today() + timedelta(days=1)), "gift_date": str(today() + timedelta(days=2))}).json()
    path = f"/api/groups/{group['id']}"
    for h in people[1:3]:
        assert client.post("/api/groups/join", headers=h, json={"code": group["invite_code"]}).status_code == 200
    wish = client.post(path + "/wishlist", headers=people[1], json={"title": "Чай & кружка"}).json()
    anti = client.post(path + "/wishlist", headers=people[1], json={"title": "Арахис", "is_anti_wish": True}).json()
    assert anti["marketplace_links"] == {}
    for name, expected in [("kaspi", "kaspi.kz"), ("wildberries", "www.wildberries.kz")]:
        link = urlsplit(wish["marketplace_links"][name])
        assert link.scheme == "https" and link.hostname == expected
        assert list(parse_qs(link.query).values()) == [["Чай & кружка"]]
    assert client.post(path + "/draw", headers=people[0]).status_code == 200
    santa = next(h for h in people[:3] if client.get(path + "/my-target", headers=h).json()["recipient"]["id"] == ids[1])
    result = client.get(path + "/my-target", headers=santa).json()
    assert next(item for item in result["wishlist"] if item["id"] == wish["id"])["marketplace_links"] == wish["marketplace_links"]
    assert client.get(path + "/my-target", headers=people[3]).status_code == 404
    monkeypatch.setattr(ai, "suggest_gifts", lambda **kwargs: [{"title": "Книга", "why": "интересно", "price": 10, "search_query": "Книга & чай"}])
    idea = client.get(path + "/gift-ideas", headers=santa).json()["ideas"][0]
    assert parse_qs(urlsplit(idea["marketplace_links"]["kaspi"]).query)["text"] == ["Книга & чай"]


def test_bot_only_replies_to_private_commands(monkeypatch):
    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", BOT_TOKEN)
    monkeypatch.setattr(config, "TELEGRAM_WEBAPP_URL", "https://example.com/app")
    bot.validate_settings()
    sent = []
    bot.handle_update({"message": {"chat": {"id": 100, "type": "private"}, "text": "/start"}}, send=lambda method, payload: sent.append((method, payload)))
    assert sent[0][0] == "sendMessage" and sent[0][1]["chat_id"] == 100
    assert sent[0][1]["reply_markup"]["inline_keyboard"][0][0]["web_app"]["url"] == "https://example.com/app"
    bot.handle_update({"message": {"chat": {"id": 100, "type": "group"}, "text": "/start"}}, send=lambda *args: sent.append(args))
    bot.handle_update({"message": {"chat": {"id": 100, "type": "private"}, "text": "hello"}}, send=lambda *args: sent.append(args))
    assert len(sent) == 1


def test_bot_can_answer_before_miniapp_is_available(monkeypatch):
    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", BOT_TOKEN)
    monkeypatch.setattr(config, "TELEGRAM_WEBAPP_URL", "")
    bot.validate_settings()
    sent = []
    bot.handle_update({"message": {"chat": {"id": 100, "type": "private"}, "text": "/start"}},
                      send=lambda method, payload: sent.append((method, payload)))
    assert sent[0][0] == "sendMessage"
    assert "пока готовится" in sent[0][1]["text"]
    assert "reply_markup" not in sent[0][1]


def test_bot_rejects_insecure_miniapp_url(monkeypatch):
    import pytest
    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", BOT_TOKEN)
    monkeypatch.setattr(config, "TELEGRAM_WEBAPP_URL", "http://example.com")
    with pytest.raises(RuntimeError, match="public HTTPS URL"):
        bot.validate_settings()
