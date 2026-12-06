import hashlib
import hmac
import time
from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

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


def test_telegram_widget_signature_and_time_boundaries(client, monkeypatch):
    from app import auth

    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", BOT_TOKEN)
    monkeypatch.setattr(auth.time, "time", lambda: 1_700_000_000)
    for offset, status in [(0, 200), (-86400, 200), (-86401, 401), (30, 200), (31, 401)]:
        payload = telegram_payload(id=777, first_name="Test", auth_date=1_700_000_000 + offset)
        original = payload.copy()
        response = client.post("/api/auth/telegram", json=payload)
        assert response.status_code == status
        if status == 401:
            assert response.json()["code"] == "telegram_expired"
        auth_data = payload.copy()
        if status == 200:
            auth.check_telegram_login(auth_data)
            assert auth_data == original

    payload = telegram_payload(id=777, first_name="Test")
    assert client.post("/api/auth/telegram", json={**payload, "hash": payload["hash"].upper()}).status_code == 200
    for bad_hash in ("", "я" * 64, "0" * 63, "0" * 64):
        response = client.post("/api/auth/telegram", json={**payload, "hash": bad_hash})
        assert response.status_code == 401 and response.json()["code"] == "telegram_bad_signature"
    stale = telegram_payload(id=777, first_name="Test", auth_date=1_699_900_000)
    assert client.post("/api/auth/telegram", json={**stale, "hash": "0" * 64}).json()["code"] == "telegram_bad_signature"
    assert client.post("/api/auth/telegram", json={k: v for k, v in payload.items() if k != "hash"}).status_code == 422
    assert client.post("/api/auth/telegram", json={**payload, "hash": 1}).status_code == 422


def test_widget_login_recovers_from_concurrent_creation(monkeypatch):
    from app.routers import auth as routes
    from app.schemas import TelegramIn

    monkeypatch.setattr(routes, "check_telegram_login", lambda data: None)
    monkeypatch.setattr(routes, "rate_limit", lambda *args, **kwargs: None)
    monkeypatch.setattr(routes, "make_token", lambda user: {"id": user.id})
    payload = TelegramIn(id=7, first_name="Test", auth_date=1, hash="x")
    request = SimpleNamespace(client=SimpleNamespace(host="test"))
    failure = IntegrityError("insert", {}, Exception("unique"))
    winner = SimpleNamespace(id=42, is_deleted=False)
    db = Mock()
    db.scalar.side_effect = [None, winner]
    db.commit.side_effect = failure
    assert routes.login_telegram(payload, request, db) == {"id": 42}
    db.rollback.assert_called_once()

    db = Mock()
    db.scalar.side_effect = [None, None]
    db.commit.side_effect = failure
    with pytest.raises(IntegrityError):
        routes.login_telegram(payload, request, db)
    db.rollback.assert_called_once()

    for results in ([SimpleNamespace(id=42, is_deleted=True)], [None, SimpleNamespace(id=42, is_deleted=True)]):
        db = Mock()
        db.scalar.side_effect = results
        db.commit.side_effect = failure
        with pytest.raises(HTTPException) as exc:
            routes.login_telegram(payload, request, db)
        assert exc.value.status_code == 401


def test_widget_link_only_translates_confirmed_conflicts(monkeypatch):
    from app.routers import users as routes
    from app.schemas import TelegramIn

    monkeypatch.setattr(routes, "check_telegram_login", lambda data: None)
    payload = TelegramIn(id=7, first_name="Test", auth_date=1, hash="x")
    failure = IntegrityError("update", {}, Exception("constraint"))
    for owner, expected in [(42, HTTPException), (None, IntegrityError)]:
        db = Mock()
        db.scalar.side_effect = [None, owner]
        db.commit.side_effect = failure
        with pytest.raises(expected) as exc:
            routes.link_telegram(payload, db, SimpleNamespace(id=1, telegram_id=None))
        db.rollback.assert_called_once()
        if owner:
            assert exc.value.status_code == 409 and exc.value.detail == "telegram_taken"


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
    group, url = new_group(client, people)
    client.post(url + "/wishlist", headers=people[0], json={"title": "секрет"})
    client.post(url + "/draw", headers=people[0])
    client.post(url + "/chat/target", headers=people[0], json={"text": "личное сообщение"})

    assert client.request("DELETE", "/api/users/me", headers=people[0], json={"password": "nope"}).status_code == 401
    assert client.request("DELETE", "/api/users/me", headers=people[0], json={"password": "password123"}).status_code == 204
    assert client.get("/api/users/me", headers=people[0]).status_code == 401

    # организатор передан, пары остались целыми
    assert client.get(url, headers=people[1]).json()["role"] == "organizer"
    with SessionLocal() as db:
        db.get(Group, group["id"]).gift_date = today()
        db.commit()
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


def test_draw_date_must_be_in_future(client):
    organizer = signup(client, "early")
    r = client.post("/api/groups", headers=organizer, json={
        "title": "Офис", "budget": 5000, "draw_date": str(today()), "gift_date": str(today() + timedelta(days=3)),
    })
    assert r.status_code == 422 and r.json()["code"] == "draw_date_too_early"


def test_members_see_exclusions(client):
    people = [signup(client, n) for n in ["ex1", "ex2", "ex3"]]
    ids = [me(client, h)["id"] for h in people]
    _, url = new_group(client, people)
    client.post(url + "/exclusions", headers=people[0], json={"giver_id": ids[1], "receiver_id": ids[2], "mutual": True})
    visible = client.get(url + "/exclusions", headers=people[1]).json()
    assert {(e["giver_id"], e["receiver_id"]) for e in visible} == {(ids[1], ids[2]), (ids[2], ids[1])}


def test_member_sizes_and_interests_visible_only_to_santa(client):
    people = [signup(client, n) for n in ["sz1", "sz2", "sz3"]]
    _, url = new_group(client, people)
    assert client.get(url + "/me", headers=people[1]).json() == {"sizes": None, "interests": None}
    client.put(url + "/me", headers=people[1], json={"sizes": "M, обувь 38", "interests": "йога"})
    assert client.get(url + "/me", headers=people[1]).json() == {"sizes": "M, обувь 38", "interests": "йога"}
    client.post(url + "/draw", headers=people[0])
    santa = next(h for h in people if client.get(url + "/my-target", headers=h).json()["recipient"]["name"] == "sz2")
    target = client.get(url + "/my-target", headers=santa).json()
    assert target["sizes"] == "M, обувь 38" and target["interests"] == "йога"


def test_profile_photo_upload(client):
    headers = signup(client, "photo")
    photo = "data:image/jpeg;base64," + "A" * 20000
    r = client.patch("/api/users/me", headers=headers, json={"name": "photo", "avatar_url": photo})
    assert r.status_code == 200 and r.json()["avatar_url"] == photo
    assert client.patch("/api/users/me", headers=headers, json={"name": "photo", "avatar_url": "https://t.me/i/a.jpg"}).status_code == 200
    for bad in ["javascript:alert(1)", "http://x.kz/a.png", "data:text/html;base64,AAAA"]:
        assert client.patch("/api/users/me", headers=headers, json={"name": "photo", "avatar_url": bad}).status_code == 422
    assert client.patch("/api/users/me", headers=headers, json={"name": "photo", "avatar_url": None}).json()["avatar_url"] is None
