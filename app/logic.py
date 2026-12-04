"""Общая логика групп: жеребьёвка, уведомления, проверки доступа."""
from datetime import date, datetime, time, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import config
from .draw import make_assignments
from .models import Assignment, Exclusion, Group, Member, Notification, User


def today() -> date:
    return (datetime.now(timezone.utc) + timedelta(minutes=config.UTC_OFFSET_MINUTES)).date()


def notify(db: Session, user_id: int, kind: str, when: datetime | None = None) -> None:
    db.add(Notification(user_id=user_id, kind=kind, send_after=when or datetime.now(timezone.utc)))


def get_group_for_member(db: Session, group_id: int, user: User, lock: bool = False) -> Group:
    query = select(Group).where(Group.id == group_id)
    if lock:
        query = query.with_for_update()
    group = db.scalar(query)
    is_member = group and db.scalar(select(Member.id).where(Member.group_id == group_id, Member.user_id == user.id))
    if not is_member:
        raise HTTPException(404, "Группа не найдена")
    return group


def require_owner(group: Group, user: User) -> None:
    if group.owner_id != user.id:
        raise HTTPException(403, "Это может сделать только организатор")


def run_draw(db: Session, group: Group) -> None:
    """Проводит жеребьёвку. Если она невозможна — ValueError с понятным текстом, в базу ничего не пишется."""
    member_ids = list(db.scalars(select(Member.user_id).where(Member.group_id == group.id)))
    excluded = {(e.giver_id, e.receiver_id) for e in db.scalars(select(Exclusion).where(Exclusion.group_id == group.id))}
    pairs = make_assignments(member_ids, excluded)

    for giver, receiver in pairs.items():
        db.add(Assignment(group_id=group.id, giver_id=giver, receiver_id=receiver))
    group.status = "drawn"

    # напоминание — утром за день до вручения по местному времени
    remind_at = datetime.combine(group.gift_date - timedelta(days=1), time(9, 0), timezone.utc)
    remind_at -= timedelta(minutes=config.UTC_OFFSET_MINUTES)
    for user_id in member_ids:
        notify(db, user_id, "draw")
        notify(db, user_id, "reminder", max(remind_at, datetime.now(timezone.utc)))


def auto_draw(db: Session) -> int:
    """Жеребьёвка для групп, у которых наступила дата. Вызывается воркером и при открытии группы."""
    due = list(db.scalars(select(Group.id).where(Group.status == "open", Group.draw_date <= today())))
    done = 0
    for group_id in due:
        group = db.scalar(select(Group).where(Group.id == group_id).with_for_update(skip_locked=True))
        if not group or group.status != "open":
            db.rollback()
            continue
        try:
            run_draw(db, group)
            db.commit()
            done += 1
        except ValueError:
            # мало участников или мешают исключения — ждём, пока организатор поправит
            db.rollback()
    return done
