from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app import bot, config
from app.db import Base, SessionLocal, engine
from app.models import Assignment, Group, Member, Notification, User, Wish
from app.worker import process_queue


@pytest.fixture
def database():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


def test_bot_shows_only_the_requesting_users_group_and_recipient(database):
    with SessionLocal() as db:
        santa = User(name="Санта", telegram_id=1001)
        target = User(name="Получатель", telegram_id=1002)
        stranger = User(name="Посторонний", telegram_id=1003)
        db.add_all([santa, target, stranger])
        db.flush()
        group = Group(title="Друзья", budget=5000, currency="KZT", draw_date=date(2030, 1, 1),
                      gift_date=date(2030, 1, 2), invite_code="test-code", owner_id=santa.id, status="drawn")
        db.add(group)
        db.flush()
        db.add_all([Member(group_id=group.id, user_id=santa.id), Member(group_id=group.id, user_id=target.id),
                    Assignment(group_id=group.id, giver_id=santa.id, receiver_id=target.id),
                    Wish(group_id=group.id, user_id=target.id, title="Книга"),
                    Wish(group_id=group.id, user_id=target.id, title="Орехи", is_anti_wish=True)])
        db.commit()
        group_id = group.id

    sent = []
    def ask(user_id, text, sender_id=None, chat_type="private"):
        bot.handle_update({"message": {"chat": {"id": user_id, "type": chat_type},
                                      "from": {"id": user_id if sender_id is None else sender_id}, "text": text}},
                          send=lambda method, payload: sent.append(payload["text"]))
    ask(1001, "/groups")
    assert "Друзья" in sent[-1]
    ask(1001, f"/recipient {group_id}")
    assert "Получатель" in sent[-1] and "Книга" in sent[-1] and "Не дарить: Орехи" in sent[-1]
    ask(1003, f"/recipient {group_id}")
    assert "Получатель" not in sent[-1] and "не найдена" in sent[-1]
    ask(1002, f"/recipient {group_id}")
    assert "Получатель" not in sent[-1] and "ещё не проведена" in sent[-1]
    count = len(sent)
    ask(1001, "/groups", sender_id=1003)
    ask(1001, "/groups", chat_type="group")
    assert len(sent) == count


def test_notification_retry_does_not_repeat_successful_channel(database, monkeypatch):
    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", "test-token")
    monkeypatch.setattr(config, "SMTP_HOST", "smtp.test")
    with SessionLocal() as db:
        user = User(name="Участник", telegram_id=1234, email="participant@example.com")
        db.add(user)
        db.flush()
        db.add(Notification(user_id=user.id, kind="draw"))
        db.commit()

    telegram = []
    def broken_email(*args):
        raise OSError("smtp unavailable")
    assert process_queue(email_sender=broken_email, tg_sender=lambda *args: telegram.append(args)) == 0
    with SessionLocal() as db:
        notification = db.scalar(select(Notification))
        assert notification.telegram_sent_at is not None and notification.email_sent_at is None
        assert notification.sent_at is None and notification.attempts == 1
        notification.send_after = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.commit()

    email = []
    assert process_queue(email_sender=lambda *args: email.append(args), tg_sender=lambda *args: telegram.append(args)) == 1
    assert len(telegram) == 1 and len(email) == 1
    with SessionLocal() as db:
        notification = db.scalar(select(Notification))
        assert notification.sent_at and notification.email_sent_at and notification.telegram_sent_at
