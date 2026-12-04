import hashlib
import hmac
import os
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

temp_dir = tempfile.TemporaryDirectory()
test_url = os.environ.get("TEST_DATABASE_URL")
if test_url and not test_url.split("?", 1)[0].endswith("/santa_test"):
    raise RuntimeError("TEST_DATABASE_URL must point to a dedicated database named santa_test")
os.environ["DATABASE_URL"] = test_url or ("sqlite:///" + (Path(temp_dir.name) / "test.db").as_posix())
os.environ["JWT_SECRET"] = "test-only-secret-at-least-thirty-two-bytes"

from app.db import Base, SessionLocal, engine  # noqa: E402
from app.draw import make_assignments  # noqa: E402
from app.main import app  # noqa: E402
from app.maintenance import cleanup  # noqa: E402
from app.models import AuthSession, Group, Message, Notification, User, Wish  # noqa: E402
from app.worker import deliver_one, smtp_send  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TELEGRAM_TOKEN = "123456:TEST_TELEGRAM_BOT_TOKEN"


@pytest.fixture(scope="session", autouse=True)
def cleanup_database():
    yield
    engine.dispose()
    temp_dir.cleanup()


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestClient(app) as client:
        yield client


def register(client, name):
    response = client.post(
        "/api/auth/register",
        json={"email": name + "@example.com", "password": "good-password-123", "name": name},
    )
    assert response.status_code == 201, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def day(offset: int) -> str:
    return (datetime.now(timezone.utc).date() + timedelta(days=offset)).isoformat()


def make_group(client, auth, title="Group", draw_offset=1, gift_offset=1):
    response = client.post(
        "/api/groups",
        headers=auth[0],
        json={"title": title, "budget": 5000, "currency": "KZT", "draw_date": day(draw_offset), "gift_date": day(gift_offset)},
    )
    assert response.status_code == 201, response.text
    group = response.json()
    for headers in auth[1:]:
        assert client.post("/api/groups/join", headers=headers, json={"code": group["invite_code"]}).status_code == 200
    return group, f"/api/groups/{group['id']}"


def signed_telegram(payload: dict) -> dict:
    check_string = "\n".join(f"{k}={payload[k]}" for k in sorted(payload))
    secret_key = hashlib.sha256(TELEGRAM_TOKEN.encode("utf-8")).digest()
    return {**payload, "hash": hmac.new(secret_key, check_string.encode("utf-8"), hashlib.sha256).hexdigest()}


def test_draw_guarantees_and_impossible():
    for _ in range(30):
        result = make_assignments([1, 2, 3, 4, 5, 6], {(1, 2), (2, 1), (3, 5)})
        assert set(result) == set(result.values()) == {1, 2, 3, 4, 5, 6}
        assert all(g != r and (g, r) not in {(1, 2), (2, 1), (3, 5)} for g, r in result.items())
    with pytest.raises(ValueError):
        make_assignments([1, 2, 3], {(1, 2), (1, 3)})
    with pytest.raises(ValueError):
        make_assignments([1, 2], set())


def test_end_to_end_and_access_controls(client):
    auth = [register(client, name) for name in ["alice", "bob", "carol", "outsider"]]
    assert client.get("/api/groups").status_code == 401
    me = [client.get("/api/users/me", headers=h).json() for h in auth]
    group, path = make_group(client, auth[:3], "Команда")
    assert client.get(path, headers=auth[3]).status_code == 404
    wish = client.post(
        path + "/wishlist",
        headers=auth[1],
        json={"title": "Книга", "comment": "Любая", "link": "https://example.com"},
    )
    assert wish.status_code == 201
    details = client.get(path, headers=auth[0]).json()
    bob_member = next(m for m in details["members"] if m["id"] == me[1]["id"])
    assert bob_member["has_wishlist"] is True

    assert client.post(path + "/draw", headers=auth[1]).status_code == 403
    assert client.get(path + "/reveal", headers=auth[0]).status_code == 403
    assert client.post(path + "/draw", headers=auth[0]).json() == {"status": "drawn"}
    assert client.post(path + "/draw", headers=auth[0]).status_code == 409
    assert client.post("/api/groups/join", headers=auth[3], json={"code": group["invite_code"]}).status_code == 409
    targets = [client.get(path + "/my-target", headers=h).json() for h in auth[:3]]
    for i, target in enumerate(targets):
        assert target["recipient"]["id"] != me[i]["id"]
    assert len({t["recipient"]["id"] for t in targets}) == 3
    giver_index = next(i for i, t in enumerate(targets) if t["recipient"]["id"] == me[1]["id"])
    assert targets[giver_index]["wishlist"][0]["title"] == "Книга"

    message = client.post(path + "/chat/target", headers=auth[giver_index], json={"text": "Какой цвет?"})
    assert message.status_code == 201
    assert set(message.json()) == {"id", "sender_role", "text", "created_at"}
    incoming = client.get(path + "/chat/santa", headers=auth[1]).json()
    assert incoming[0]["text"] == "Какой цвет?"
    assert all("giver_id" not in item and "assignment_id" not in item for item in incoming)
    assert client.get(path + "/chat/santa", headers=auth[3]).status_code == 404

    assert client.get(path + "/progress", headers=auth[1]).status_code == 403
    assert client.patch(path + "/status", headers=auth[giver_index], json={"kind": "bought", "value": True}).status_code == 200
    assert client.patch(path + "/status", headers=auth[1], json={"kind": "received", "value": True}).status_code == 200
    assert client.get(path + "/status", headers=auth[giver_index]).json()["bought"] is True
    assert client.get(path + "/status", headers=auth[1]).json()["received"] is True
    assert client.get(path + "/progress", headers=auth[0]).json() == {"total": 3, "bought": 1, "received": 1}
    assert client.post(path + "/reveal", headers=auth[1]).status_code == 403


def test_wishlist_update_after_draw_notifies_giver(client):
    auth = [register(client, name) for name in ["w1", "w2", "w3"]]
    me = [client.get("/api/users/me", headers=h).json() for h in auth]
    _, path = make_group(client, auth)
    client.post(path + "/draw", headers=auth[0])
    wish = client.post(path + "/wishlist", headers=auth[1], json={"title": "Шарф"}).json()
    assert client.patch(path + f"/wishlist/{wish['id']}", headers=auth[1], json={"title": "Шапка"}).status_code == 200
    giver_id = next(
        me[i]["id"] for i in range(3) if client.get(path + "/my-target", headers=auth[i]).json()["recipient"]["id"] == me[1]["id"]
    )
    with SessionLocal() as db:
        notes = db.scalars(select(Notification).where(Notification.kind == "wishlist")).all()
    assert len(notes) == 2 and {n.user_id for n in notes} == {giver_id}


def test_impossible_exclusions_do_not_write_partial_draw(client):
    auth = [register(client, name) for name in ["a", "b", "c"]]
    users = [client.get("/api/users/me", headers=h).json() for h in auth]
    _, path = make_group(client, auth, "Test")
    for user in users[1:]:
        r = client.post(
            path + "/exclusions",
            headers=auth[0],
            json={"giver_id": users[0]["id"], "receiver_id": user["id"], "mutual": False},
        )
        assert r.status_code == 201
    assert client.post(path + "/draw", headers=auth[0]).status_code == 409
    assert client.get(path, headers=auth[0]).json()["status"] == "open"
    assert client.get(path + "/my-target", headers=auth[0]).status_code == 404


def test_reveal_before_date_is_rejected(client):
    auth = [register(client, name) for name in ["x", "y", "z"]]
    _, path = make_group(client, auth, "Future", draw_offset=1, gift_offset=2)
    client.post(path + "/draw", headers=auth[0])
    assert client.post(path + "/reveal", headers=auth[0]).status_code == 409


def test_auto_draw_on_due_date(client):
    auth = [register(client, name) for name in ["ad1", "ad2", "ad3"]]
    group, path = make_group(client, auth, "AutoDraw")
    with SessionLocal() as db:
        g = db.get(Group, group["id"])
        g.draw_date = datetime.now(timezone.utc).date()
        db.commit()
    assert client.get(path, headers=auth[0]).json()["status"] == "drawn"


def test_telegram_login_and_photo_signature(client, monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", TELEGRAM_TOKEN)
    payload = signed_telegram(
        {
            "id": 987654321,
            "first_name": "Айым",
            "photo_url": "https://t.me/i/userpic/320/abc.jpg",
            "auth_date": int(time.time()),
        }
    )
    res = client.post("/api/auth/telegram", json=payload)
    assert res.status_code == 200, res.text
    headers = {"Authorization": "Bearer " + res.json()["access_token"]}
    me_data = client.get("/api/users/me", headers=headers).json()
    assert me_data["telegram_id"] == 987654321
    assert me_data["name"] == "Айым"
    assert me_data["avatar_url"] == "https://t.me/i/userpic/320/abc.jpg"
    # Second login reuses the same account.
    assert client.post("/api/auth/telegram", json=payload).status_code == 200
    with SessionLocal() as db:
        assert len(db.scalars(select(User).where(User.telegram_id == 987654321)).all()) == 1
    tampered = {**payload, "first_name": "Другой"}
    assert client.post("/api/auth/telegram", json=tampered).status_code == 401


def test_link_telegram_conflict(client, monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", TELEGRAM_TOKEN)
    auth = [register(client, name) for name in ["link1", "link2"]]
    payload = signed_telegram({"id": 555, "first_name": "Link", "auth_date": int(time.time())})
    first = client.post("/api/users/me/telegram", headers=auth[0], json=payload)
    assert first.status_code == 200 and first.json()["telegram_id"] == 555
    assert client.post("/api/users/me/telegram", headers=auth[1], json=payload).status_code == 409


def test_logout_revokes_token(client):
    headers = register(client, "logout")
    assert client.post("/api/auth/logout", headers=headers).status_code == 204
    assert client.get("/api/users/me", headers=headers).status_code == 401


def test_delete_account_scrubs_authored_data_and_transfers_group(client):
    auth = [register(client, name) for name in ["owner", "member", "third"]]
    owner = client.get("/api/users/me", headers=auth[0]).json()
    _, path = make_group(client, auth, draw_offset=0, gift_offset=0)
    client.post(path + "/wishlist", headers=auth[0], json={"title": "private wish"})
    client.post(path + "/draw", headers=auth[0])
    giver_index = next(
        i for i in (1, 2) if client.get(path + "/my-target", headers=auth[i]).json()["recipient"]["id"] == owner["id"]
    )
    client.post(path + "/chat/target", headers=auth[giver_index], json={"text": "reply containing sensitive details"})
    client.post(path + "/chat/target", headers=auth[0], json={"text": "private sent text"})
    assert client.request("DELETE", "/api/users/me", headers=auth[0], json={"password": "wrong"}).status_code == 401
    assert client.request("DELETE", "/api/users/me", headers=auth[0], json={"password": "good-password-123"}).status_code == 204
    assert client.get("/api/users/me", headers=auth[0]).status_code == 401
    login = client.post("/api/auth/login", json={"email": "owner@example.com", "password": "good-password-123"})
    assert login.status_code == 401
    assert client.get(path, headers=auth[1]).json()["role"] == "organizer"
    assert client.post(path + "/chat/target", headers=auth[giver_index], json={"text": "Are you there?"}).status_code == 409
    assert client.post(path + "/reveal", headers=auth[1]).status_code == 200
    assert len(client.get(path + "/reveal", headers=auth[1]).json()) == 3
    with SessionLocal() as db:
        deleted = db.get(User, owner["id"])
        assert deleted.is_deleted and deleted.email is None and deleted.password_hash is None and deleted.avatar_url is None
        assert not db.scalars(select(Wish).where(Wish.user_id == owner["id"])).all()
        assert not db.scalars(select(Message).where(Message.text == "private sent text")).all()
        assert not db.scalars(select(Message).where(Message.text == "reply containing sensitive details")).all()
        assert not db.scalars(select(Notification).where(Notification.user_id == owner["id"])).all()
        assert not db.scalars(select(AuthSession).where(AuthSession.user_id == owner["id"])).all()
    again = client.post(
        "/api/auth/register",
        json={"email": "owner@example.com", "password": "another-pass-123", "name": "new owner"},
    )
    assert again.status_code == 201


def test_delete_last_member_removes_open_group(client):
    auth = [register(client, "solo")]
    _, path = make_group(client, auth)
    assert client.request("DELETE", "/api/users/me", headers=auth[0], json={"password": "good-password-123"}).status_code == 204
    with SessionLocal() as db:
        assert db.scalars(select(Group)).all() == []


def test_notification_queue_delivery_and_retry(client, monkeypatch):
    monkeypatch.delenv("SMTP_HOST", raising=False)
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    auth = [register(client, name) for name in ["sender", "r1", "r2"]]
    _, path = make_group(client, auth)
    client.post(path + "/draw", headers=auth[0])
    client.post(path + "/chat/target", headers=auth[0], json={"text": "message body must not appear in emails"})
    with SessionLocal() as db:
        queued = db.scalars(select(Notification)).all()
        assert len(queued) == 7
        assert {n.kind for n in queued} == {"draw", "reminder", "message"}
    sent = []
    assert deliver_one(lambda address, kind: sent.append((address, kind)))
    assert len(sent) == 1

    def fail(address, kind):
        raise RuntimeError("smtp unavailable")

    assert deliver_one(fail)
    with SessionLocal() as db:
        assert len(db.scalars(select(Notification).where(Notification.sent_at.is_not(None))).all()) == 1
        failed = db.scalar(select(Notification).where(Notification.attempts == 1))
        assert failed and failed.last_error == "RuntimeError"


def test_maintenance_cleanup(client):
    register(client, "cleanup")
    with SessionLocal() as db:
        for session in db.scalars(select(AuthSession)).all():
            session.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.commit()
    sessions, _, _ = cleanup()
    assert sessions == 1


def test_email_content_and_tls(monkeypatch):
    events = []

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            events.append(("connect", host, port))

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def ehlo(self):
            pass

        def starttls(self, context):
            events.append(("tls", context.check_hostname))

        def login(self, user, password):
            events.append(("login", user))

        def send_message(self, message):
            events.append(("message", message))

    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("SMTP_FROM", "santa@example.com")
    monkeypatch.setenv("SMTP_USERNAME", "smtp-user")
    monkeypatch.setenv("SMTP_PASSWORD", "secret")
    monkeypatch.setattr("app.worker.smtplib.SMTP", FakeSMTP)
    smtp_send("member@example.com", "message")
    assert ("tls", True) in events
    mail = next(event[1] for event in events if event[0] == "message")
    assert mail["To"] == "member@example.com"
    assert "сообщение" in mail["Subject"]
    assert "secret" not in mail.as_string()


def test_worker_starts_without_jwt_secret(tmp_path):
    """The compose worker has no JWT_SECRET, so importing it must not require one."""
    env = {k: v for k, v in os.environ.items() if k != "JWT_SECRET"}
    env["DATABASE_URL"] = "sqlite:///" + (tmp_path / "w.db").as_posix()
    result = subprocess.run(
        [sys.executable, "-c", "import app.worker"], cwd=PROJECT_ROOT, env=env, capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr
