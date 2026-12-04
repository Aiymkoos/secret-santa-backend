"""Анонимный чат. У каждого два канала:
  target — я Санта и пишу своему получателю;
  santa  — пишет мой Санта, я не знаю кто это.
"""
from typing import Literal

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import CurrentUser
from ..logic import get_group_for_member, notify
from ..models import Assignment, Message, User
from ..schemas import MessageIn
from .deps import DB

router = APIRouter(prefix="/api/groups/{group_id}/chat", tags=["chat"])
Channel = Literal["target", "santa"]


def find_pair(db: Session, group_id: int, user: User, channel: str) -> Assignment:
    get_group_for_member(db, group_id, user)
    if channel == "target":
        condition = Assignment.giver_id == user.id
    else:
        condition = Assignment.receiver_id == user.id
    pair = db.scalar(select(Assignment).where(Assignment.group_id == group_id, condition))
    if not pair:
        raise HTTPException(404, "Чат появится после жеребьёвки")
    return pair


def message_json(m: Message) -> dict:
    # без id дарителя — только роль, чтобы анонимность не утекла через API
    return {"id": m.id, "sender_role": m.sender_role, "text": m.text, "created_at": m.created_at}


@router.get("/{channel}")
def read_chat(group_id: int, channel: Channel, db: DB, user: CurrentUser):
    pair = find_pair(db, group_id, user, channel)
    messages = db.scalars(select(Message).where(Message.assignment_id == pair.id).order_by(Message.id))
    return [message_json(m) for m in messages]


@router.post("/{channel}", status_code=201)
def send_message(group_id: int, channel: Channel, data: MessageIn, db: DB, user: CurrentUser):
    pair = find_pair(db, group_id, user, channel)
    other_id = pair.receiver_id if channel == "target" else pair.giver_id
    other = db.get(User, other_id)
    if other.is_deleted:
        raise HTTPException(409, "Собеседник удалил аккаунт")

    text = data.text.strip()
    if not text:
        raise HTTPException(422, "Пустое сообщение")
    msg = Message(assignment_id=pair.id, sender_role="santa" if channel == "target" else "recipient", text=text)
    db.add(msg)
    notify(db, other_id, "message")
    db.commit()
    return message_json(msg)
