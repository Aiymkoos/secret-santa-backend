import hashlib
import hmac
import time
from datetime import date, timedelta

from sqlalchemy import select

from app import config
from app.db import SessionLocal
from app.logic import today
from app.models import Group, Message, Notification, User, Wish
from app.worker import process_queue

BOT_TOKEN = "123456:test-token"


def signup(client, name):
    r = client.post("/api/auth/register", json={"email": f"{name}@test.kz", "password": "password123", "name": name})
    assert r.status_code == 201, r.text
    return {"Authorization": "Bearer " + r.json()["access_token"]}


def me(client, headers):
    return client.get("/api/users/me", headers=headers).json()


def new_group(client, people, draw_in=1, gift_in=1):
    r = client.post(
        "/api/groups",
        headers=people[0],
        json={
            "title": "Офис",
            "budget": 5000,
            "draw_date": str(today() + timedelta(days=draw_in)),
            "gift_date": str(today() + timedelta(days=gift_in)),
        },
    )
    assert r.status_code == 201, r.text
    group = r.json()
    for h in people[1:]:
        assert client.post("/api/groups/join", headers=h, json={"code": group["invite_code"]}).status_code == 200
    return group, f"/api/groups/{group['id']}"


def telegram_payload(**fields):
    data = {"auth_date": int(time.time()), **fields}
    check = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
    data["hash"] = hmac.new(hashlib.sha256(BOT_TOKEN.encode()).digest(), check.encode(), hashlib.sha256).hexdigest()
    return data


def test_full_scenario(client):
    people = [signup(client, n) for n in ["aru", "dana", "timur", "stranger"]]
    ids = [me(client, h)["id"] for h in people]
    group, url = new_group(client, people[:3])

    # приглашение по ссылке видно до вступления
    preview = client.get(f"/api/groups/invite/{group['invite_code']}").json()
    assert preview["title"] == "Офис" and preview["members_count"] == 3

    # чужой не видит группу
    assert client.get(url, headers=people[3]).status_code == 404

    client.post(url + "/wishlist", headers=people[1], json={"title": "Книга", "link": "https://example.com/book"})
    client.post(url + "/wishlist", headers=people[1], json={"title": "Носки", "is_anti_wish": True})
    client.put(url + "/me", headers=people[1], json={"sizes": "S, обувь 37", "interests": "настолки, кофе"})

    assert client.post(url + "/draw", headers=people[1]).status_code == 403  # не организатор
    assert client.post(url + "/draw", headers=people[0]).status_code == 200
    assert client.post(url + "/draw", headers=people[0]).status_code == 409
    assert client.post("/api/groups/join", headers=people[3], json={"code": group["invite_code"]}).status_code == 409

    targets = [client.get(url + "/my-target", headers=h).json() for h in people[:3]]
    receivers = [t["recipient"]["id"] for t in targets]
    assert sorted(receivers) == sorted(ids[:3])
    assert all(receivers[i] != ids[i] for i in range(3))

    santa = receivers.index(ids[1])  # кто дарит Дане
    assert targets[santa]["sizes"] == "S, обувь 37"
    assert targets[santa]["interests"] == "настолки, кофе"
    assert {w["title"] for w in targets[santa]["wishlist"]} == {"Книга", "Носки"}

    # анонимный чат
    assert client.post(url + "/chat/target", headers=people[santa], json={"text": "Какой цвет любишь?"}).status_code == 201
    inbox = client.get(url + "/chat/santa", headers=people[1]).json()
    assert inbox[0]["text"] == "Какой цвет любишь?" and inbox[0]["sender_role"] == "santa"
    assert set(inbox[0]) == {"id", "sender_role", "text", "created_at"}
    client.post(url + "/chat/santa", headers=people[1], json={"text": "Зелёный"})
    assert client.get(url + "/chat/target", headers=people[santa]).json()[1]["text"] == "Зелёный"

    # статусы и прогресс без имён
    client.patch(url + "/status", headers=people[santa], json={"kind": "bought", "value": True})
    client.patch(url + "/status", headers=people[1], json={"kind": "received", "value": True})
    assert client.get(url + "/progress", headers=people[0]).json() == {"total": 3, "bought": 1, "received": 1}
    assert client.get(url + "/progress", headers=people[1]).status_code == 403

    # раскрыть можно только в день вручения
    assert client.post(url + "/reveal", headers=people[0]).status_code == 409
    assert client.get(url + "/reveal", headers=people[0]).status_code == 403


def test_organizer_cannot_see_other_pairs(client):
    people = [signup(client, n) for n in ["org", "a", "b"]]
    _, url = new_group(client, people)
    client.post(url + "/draw", headers=people[0])
    assert client.get(url + "/my-target", headers=people[0]).status_code == 200
    # в ответах группы и прогресса нет ничего про пары
    details = client.get(url, headers=people[0]).json()
    assert "assignments" not in details and all(set(m) == {"id", "name", "avatar_url", "has_wishlist"} for m in details["members"])
    assert client.get(url + "/reveal", headers=people[0]).status_code == 403
    assert set(client.get(url + "/progress", headers=people[0]).json()) == {"total", "bought", "received"}


def test_exclusions_and_impossible_draw(client):
    people = [signup(client, n) for n in ["o", "p", "q"]]
    ids = [me(client, h)["id"] for h in people]
    _, url = new_group(client, people)
    assert client.post(url + "/exclusions", headers=people[1], json={"giver_id": ids[0], "receiver_id": ids[1]}).status_code == 403
    for target in ids[1:]:
        r = client.post(url + "/exclusions", headers=people[0], json={"giver_id": ids[0], "receiver_id": target, "mutual": False})
        assert r.status_code == 201
    r = client.post(url + "/draw", headers=people[0])
    assert r.status_code == 409 and "невозможна" in r.json()["detail"]
    assert client.get(url, headers=people[0]).json()["status"] == "open"

    first = client.get(url + "/exclusions", headers=people[0]).json()[0]
    assert client.delete(url + f"/exclusions/{first['id']}", headers=people[0]).status_code == 204
    assert client.post(url + "/draw", headers=people[0]).status_code == 200


def test_auto_draw_and_reveal_on_gift_day(client):
    people = [signup(client, n) for n in ["x", "y", "z"]]
    group, url = new_group(client, people)
    with SessionLocal() as db:
        g = db.get(Group, group["id"])
        g.draw_date = g.gift_date = today()
        db.commit()
    assert client.get(url, headers=people[0]).json()["status"] == "drawn"
    assert client.post(url + "/reveal", headers=people[0]).status_code == 200
    assert len(client.get(url + "/reveal", headers=people[2]).json()) == 3


def test_wishlist_change_notifies_santa(client):
    people = [signup(client, n) for n in ["w1", "w2", "w3"]]
    _, url = new_group(client, people)
    client.post(url + "/draw", headers=people[0])
    wish = client.post(url + "/wishlist", headers=people[1], json={"title": "Шарф"}).json()
    client.patch(url + f"/wishlist/{wish['id']}", headers=people[1], json={"title": "Шапка"})
    with SessionLocal() as db:
        assert len(db.scalars(select(Notification).where(Notification.kind == "wishlist")).all()) == 2


def test_telegram_login(client, monkeypatch):
    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", BOT_TOKEN)
    payload = telegram_payload(id=777, first_name="Айым", photo_url="https://t.me/i/userpic/320/a.jpg")
    r = client.post("/api/auth/telegram", json=payload)
    assert r.status_code == 200, r.text
    profile = me(client, {"Authorization": "Bearer " + r.json()["access_token"]})
    assert profile["telegram_id"] == 777 and profile["name"] == "Айым"
    assert profile["avatar_url"].startswith("https://t.me/")

    assert client.post("/api/auth/telegram", json={**payload, "first_name": "Фейк"}).status_code == 401


def test_link_telegram_to_email_account(client, monkeypatch):
    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", BOT_TOKEN)
    a, b = signup(client, "l1"), signup(client, "l2")
    payload = telegram_payload(id=555, first_name="L")
    assert client.post("/api/users/me/telegram", headers=a, json=payload).json()["telegram_id"] == 555
    assert client.post("/api/users/me/telegram", headers=b, json=payload).status_code == 409


def test_wrong_password_and_rate_limit(client):
    signup(client, "lim")
    for _ in range(5):
        assert client.post("/api/auth/login", json={"email": "lim@test.kz", "password": "wrong-pass"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "lim@test.kz", "password": "password123"}).status_code == 429


def test_delete_account(client):
    people = [signup(client, n) for n in ["owner", "m1", "m2"]]
    owner_id = me(client, people[0])["id"]
    _, url = new_group(client, people, draw_in=0, gift_in=0)
    client.post(url + "/wishlist", headers=people[0], json={"title": "секрет"})
    client.post(url + "/draw", headers=people[0])
    client.post(url + "/chat/target", headers=people[0], json={"text": "личное сообщение"})

    assert client.request("DELETE", "/api/users/me", headers=people[0], json={"password": "nope"}).status_code == 401
    assert client.request("DELETE", "/api/users/me", headers=people[0], json={"password": "password123"}).status_code == 204
    assert client.get("/api/users/me", headers=people[0]).status_code == 401

    # организатор передан, пары остались целыми
    assert client.get(url, headers=people[1]).json()["role"] == "organizer"
    assert client.post(url + "/reveal", headers=people[1]).status_code == 200
    with SessionLocal() as db:
        user = db.get(User, owner_id)
        assert user.is_deleted and user.email is None and user.password_hash is None
        assert not db.scalars(select(Wish).where(Wish.user_id == owner_id)).all()
        assert not db.scalars(select(Message).where(Message.text == "личное сообщение")).all()

    # почту можно занять заново
    assert client.post("/api/auth/register", json={"email": "owner@test.kz", "password": "password123", "name": "new"}).status_code == 201


def test_notifications_are_sent_and_retried(client, monkeypatch):
    monkeypatch.setattr(config, "SMTP_HOST", "smtp.test")
    people = [signup(client, n) for n in ["n1", "n2", "n3"]]
    _, url = new_group(client, people)
    client.post(url + "/draw", headers=people[0])

    sent = []
    process_queue(email_sender=lambda to, subject, text: sent.append(text))
    assert sum("Жеребьёвка прошла" in text for text in sent) == 3

    client.post(url + "/chat/target", headers=people[0], json={"text": "привет"})

    def broken(*args):
        raise OSError("smtp down")

    assert process_queue(email_sender=broken) == 0
    with SessionLocal() as db:
        failed = db.scalar(select(Notification).where(Notification.kind == "message"))
        assert failed.attempts == 1 and failed.sent_at is None


def test_errors_in_three_languages(client):
    headers = signup(client, "lang")
    for lang, text in [("kk", "Топ табылмады"), ("ru", "Группа не найдена"), ("en", "Group not found")]:
        r = client.get("/api/groups/999", headers={**headers, "Accept-Language": lang})
        assert r.status_code == 404
        assert r.json() == {"detail": text, "code": "group_not_found"}


def test_notifications_use_user_language(client, monkeypatch):
    monkeypatch.setattr(config, "SMTP_HOST", "smtp.test")
    people = [signup(client, n) for n in ["kz1", "kz2", "kz3"]]
    client.patch("/api/users/me", headers=people[0], json={"name": "kz1", "language": "kk"})
    _, url = new_group(client, people)
    client.post(url + "/draw", headers=people[0])
    sent = []
    process_queue(email_sender=lambda to, subject, text: sent.append((to, subject, text)))
    kazakh = [s for s in sent if s[0] == "kz1@test.kz" and "Жеребе тартылды" in s[2]]
    assert kazakh and kazakh[0][1] == "Жасырын Аяз Ата"


def test_gift_ideas(client, monkeypatch):
    from app import ai

    people = [signup(client, n) for n in ["g1", "g2", "g3"]]
    ids = [me(client, h)["id"] for h in people]
    _, url = new_group(client, people)

    # до жеребьёвки подсказок нет
    assert client.get(url + "/gift-ideas", headers=people[0]).status_code == 404
    client.post(url + "/draw", headers=people[0])

    santa = next(i for i in range(3) if client.get(url + "/my-target", headers=people[i]).json()["recipient"]["id"] == ids[1])
    client.post(url + "/wishlist", headers=people[1], json={"title": "Термокружка"})
    client.post(url + "/wishlist", headers=people[1], json={"title": "Свечи", "is_anti_wish": True})
    client.put(url + "/me", headers=people[1], json={"interests": "горы, кофе"})

    # без ключа — понятная ошибка
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "")
    assert client.get(url + "/gift-ideas", headers=people[santa]).json()["code"] == "ai_not_configured"

    calls = []

    def fake_suggest(**kwargs):
        calls.append(kwargs)
        return [{"title": "Термос", "why": "для походов", "price": 4500, "search_query": "термос 0.5"}]

    monkeypatch.setattr(ai, "suggest_gifts", fake_suggest)
    r = client.get(url + "/gift-ideas", headers=people[santa])
    assert r.status_code == 200 and r.json()["ideas"][0]["title"] == "Термос"
    sent = calls[0]
    assert sent["wishes"] == ["Термокружка"] and sent["anti_wishes"] == ["Свечи"]
    assert sent["interests"] == "горы, кофе" and sent["budget"] == 5000


def test_gift_prompt_contains_everything():
    from app.ai import build_prompt

    prompt = build_prompt(["Книга"], ["Носки"], "театр", "M", 5000, "KZT")
    for part in ["5000 KZT", "Книга", "Носки", "театр", "M"]:
        assert part in prompt
