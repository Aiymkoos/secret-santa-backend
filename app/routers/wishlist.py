from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import CurrentUser
from ..logic import get_group_for_member, notify
from ..models import Assignment, User, Wish
from ..marketplaces import search_links
from ..schemas import WishIn
from .deps import DB

router = APIRouter(prefix="/api/groups/{group_id}/wishlist", tags=["wishlist"])


def wish_json(w: Wish) -> dict:
    return {"id": w.id, "title": w.title, "comment": w.comment, "link": w.link, "is_anti_wish": w.is_anti_wish,
            "marketplace_links": {} if w.is_anti_wish else search_links(w.title)}


def notify_my_santa(db: Session, group_id: int, user: User) -> None:
    """Если жеребьёвка уже была — даём дарителю знать, что вишлист поменялся."""
    santa_id = db.scalar(select(Assignment.giver_id).where(Assignment.group_id == group_id, Assignment.receiver_id == user.id))
    if santa_id:
        notify(db, santa_id, "wishlist")


def fill(wish: Wish, data: WishIn) -> None:
    wish.title = data.title.strip()
    wish.comment = (data.comment or "").strip() or None
    wish.link = str(data.link) if data.link else None
    wish.is_anti_wish = data.is_anti_wish


def get_my_wish(db: Session, group_id: int, wish_id: int, user: User) -> Wish:
    wish = db.scalar(select(Wish).where(Wish.id == wish_id, Wish.group_id == group_id, Wish.user_id == user.id))
    if not wish:
        raise HTTPException(404, "wish_not_found")
    return wish


@router.get("")
def my_wishlist(group_id: int, db: DB, user: CurrentUser):
    get_group_for_member(db, group_id, user)
    return [wish_json(w) for w in db.scalars(select(Wish).where(Wish.group_id == group_id, Wish.user_id == user.id))]


@router.post("", status_code=201)
def add_wish(group_id: int, data: WishIn, db: DB, user: CurrentUser):
    get_group_for_member(db, group_id, user)
    wish = Wish(group_id=group_id, user_id=user.id)
    fill(wish, data)
    db.add(wish)
    notify_my_santa(db, group_id, user)
    db.commit()
    return wish_json(wish)


@router.patch("/{wish_id}")
def edit_wish(group_id: int, wish_id: int, data: WishIn, db: DB, user: CurrentUser):
    get_group_for_member(db, group_id, user)
    wish = get_my_wish(db, group_id, wish_id, user)
    fill(wish, data)
    notify_my_santa(db, group_id, user)
    db.commit()
    return wish_json(wish)


@router.delete("/{wish_id}", status_code=204)
def delete_wish(group_id: int, wish_id: int, db: DB, user: CurrentUser):
    get_group_for_member(db, group_id, user)
    db.delete(get_my_wish(db, group_id, wish_id, user))
    db.commit()
