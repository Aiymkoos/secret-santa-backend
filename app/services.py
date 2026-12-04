"""Draw and notification logic shared by the API and the background worker.

Kept separate from app.main so the worker does not need JWT_SECRET or CORS settings.
"""
import os
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from .draw import make_assignments
from .models import Assignment, Exclusion, Group, Member, Notification, User

date_offset_minutes = int(os.getenv("DATE_CHECK_OFFSET_MINUTES", "0"))


def current_business_date() -> date:
    return (datetime.now(timezone.utc) + timedelta(minutes=date_offset_minutes)).date()


def execute_draw_for_group(db: Session, group: Group) -> None:
    members = list(db.scalars(select(Member.user_id).where(Member.group_id == group.id)).all())
    exclusions = {
        (e.giver_id, e.receiver_id)
        for e in db.scalars(select(Exclusion).where(Exclusion.group_id == group.id)).all()
    }
    result = make_assignments(members, exclusions)
    db.add_all(
        [Assignment(group_id=group.id, giver_id=giver, receiver_id=receiver) for giver, receiver in result.items()]
    )
    group.status = "drawn"
    now = datetime.now(timezone.utc)
    notify_at = datetime.combine(group.gift_date - timedelta(days=1), datetime.min.time(), timezone.utc)
    notify_at -= timedelta(minutes=date_offset_minutes)
    for member_id in members:
        db.add(Notification(user_id=member_id, group_id=group.id, kind="draw", event_key=f"draw:{group.id}", available_at=now))
        db.add(
            Notification(
                user_id=member_id,
                group_id=group.id,
                kind="reminder",
                event_key=f"reminder:{group.id}",
                available_at=max(now, notify_at),
            )
        )


def auto_draw_due_groups(db: Session) -> int:
    """Draw every open group whose draw_date has come. Groups that cannot be drawn stay open."""
    today = current_business_date()
    due_ids = list(db.scalars(select(Group.id).where(Group.status == "open", Group.draw_date <= today)).all())
    db.rollback()
    drawn_count = 0
    for gid in due_ids:
        group = db.scalar(select(Group).where(Group.id == gid).with_for_update(skip_locked=True))
        if not group or group.status != "open" or group.draw_date > today:
            db.rollback()
            continue
        try:
            execute_draw_for_group(db, group)
            db.commit()
            drawn_count += 1
        except ValueError:
            db.rollback()
    return drawn_count


def notify_giver_if_drawn(db: Session, group_id: int, receiver_id: int, stamp: str) -> None:
    assignment = db.scalar(
        select(Assignment).where(Assignment.group_id == group_id, Assignment.receiver_id == receiver_id)
    )
    if not assignment:
        return
    giver = db.get(User, assignment.giver_id)
    if not giver or giver.is_deleted:
        return
    db.add(
        Notification(
            user_id=giver.id,
            group_id=group_id,
            kind="wishlist",
            event_key=f"wish:{assignment.id}:{stamp}",
            available_at=datetime.now(timezone.utc),
        )
    )
