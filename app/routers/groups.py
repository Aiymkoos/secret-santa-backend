import secrets

from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from ..auth import CurrentUser
from ..logic import auto_draw, get_group_for_member, require_owner, run_draw, today
from ..models import Assignment, Exclusion, Group, Member, User, Wish
from ..schemas import ExclusionIn, GroupIn, JoinIn, SizesIn, StatusIn
from .deps import DB
from .users import public_user
from .wishlist import wish_json

router = APIRouter(prefix="/api/groups", tags=["groups"])


def group_json(g: Group, user: User) -> dict:
    return {
        "id": g.id,
        "title": g.title,
        "budget": g.budget,
        "currency": g.currency,
        "draw_date": g.draw_date,
        "gift_date": g.gift_date,
        "status": g.status,
        "role": "organizer" if g.owner_id == user.id else "member",
        "invite_code": g.invite_code,
    }


@router.post("", status_code=201)
def create_group(data: GroupIn, db: DB, user: CurrentUser):
    group = Group(
        title=data.title.strip(),
        budget=data.budget,
        currency=data.currency,
        draw_date=data.draw_date,
        gift_date=data.gift_date,
        invite_code=secrets.token_urlsafe(6),
        owner_id=user.id,
    )
    db.add(group)
    db.flush()
    db.add(Member(group_id=group.id, user_id=user.id))
    db.commit()
    return group_json(group, user)


@router.get("")
def my_groups(db: DB, user: CurrentUser):
    auto_draw(db)
    groups = db.scalars(select(Group).join(Member, Member.group_id == Group.id).where(Member.user_id == user.id))
    return [group_json(g, user) for g in groups]


@router.get("/invite/{code}")
def invite_preview(code: str, db: DB):
    """Для страницы приглашения по ссылке: показываем, куда зовут, ещё до входа."""
    group = db.scalar(select(Group).where(Group.invite_code == code))
    if not group:
        raise HTTPException(404, "Приглашение не найдено")
    members = db.scalar(select(func.count()).select_from(Member).where(Member.group_id == group.id))
    return {
        "title": group.title,
        "budget": group.budget,
        "currency": group.currency,
        "gift_date": group.gift_date,
        "members_count": members,
        "is_open": group.status == "open",
    }


@router.post("/join")
def join_group(data: JoinIn, db: DB, user: CurrentUser):
    group = db.scalar(select(Group).where(Group.invite_code == data.code))
    if not group:
        raise HTTPException(404, "Приглашение не найдено")
    if group.status != "open":
        raise HTTPException(409, "Жеребьёвка в этой группе уже прошла")
    db.add(Member(group_id=group.id, user_id=user.id))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()  # уже состоит в группе
    return group_json(group, user)


@router.get("/{group_id}")
def group_details(group_id: int, db: DB, user: CurrentUser):
    auto_draw(db)
    group = get_group_for_member(db, group_id, user)
    members = db.scalars(select(User).join(Member, Member.user_id == User.id).where(Member.group_id == group_id))
    with_wishlist = set(db.scalars(select(Wish.user_id).where(Wish.group_id == group_id, Wish.is_anti_wish.is_(False))))
    return {
        **group_json(group, user),
        "members": [{**public_user(m), "has_wishlist": m.id in with_wishlist} for m in members],
    }


@router.put("/{group_id}/sizes")
def set_my_sizes(group_id: int, data: SizesIn, db: DB, user: CurrentUser):
    get_group_for_member(db, group_id, user)
    member = db.scalar(select(Member).where(Member.group_id == group_id, Member.user_id == user.id))
    member.sizes = (data.sizes or "").strip() or None
    db.commit()
    return {"sizes": member.sizes}


# ---- исключения и жеребьёвка (только организатор) ----

@router.get("/{group_id}/exclusions")
def list_exclusions(group_id: int, db: DB, user: CurrentUser):
    group = get_group_for_member(db, group_id, user)
    require_owner(group, user)
    rows = db.scalars(select(Exclusion).where(Exclusion.group_id == group_id))
    return [{"id": e.id, "giver_id": e.giver_id, "receiver_id": e.receiver_id} for e in rows]


@router.post("/{group_id}/exclusions", status_code=201)
def add_exclusion(group_id: int, data: ExclusionIn, db: DB, user: CurrentUser):
    group = get_group_for_member(db, group_id, user, lock=True)
    require_owner(group, user)
    if group.status != "open":
        raise HTTPException(409, "Жеребьёвка уже прошла")
    member_ids = set(db.scalars(select(Member.user_id).where(Member.group_id == group_id)))
    if data.giver_id == data.receiver_id or not {data.giver_id, data.receiver_id} <= member_ids:
        raise HTTPException(422, "Выберите двух разных участников группы")

    pairs = [(data.giver_id, data.receiver_id)]
    if data.mutual:
        pairs.append((data.receiver_id, data.giver_id))
    existing = {(e.giver_id, e.receiver_id) for e in db.scalars(select(Exclusion).where(Exclusion.group_id == group_id))}
    for giver, receiver in pairs:
        if (giver, receiver) not in existing:
            db.add(Exclusion(group_id=group_id, giver_id=giver, receiver_id=receiver))
    db.commit()
    return {"ok": True}


@router.delete("/{group_id}/exclusions/{exclusion_id}", status_code=204)
def delete_exclusion(group_id: int, exclusion_id: int, db: DB, user: CurrentUser):
    group = get_group_for_member(db, group_id, user, lock=True)
    require_owner(group, user)
    if group.status != "open":
        raise HTTPException(409, "Жеребьёвка уже прошла")
    exclusion = db.scalar(select(Exclusion).where(Exclusion.id == exclusion_id, Exclusion.group_id == group_id))
    if not exclusion:
        raise HTTPException(404, "Исключение не найдено")
    db.delete(exclusion)
    db.commit()


@router.post("/{group_id}/draw")
def draw(group_id: int, db: DB, user: CurrentUser):
    group = get_group_for_member(db, group_id, user, lock=True)
    require_owner(group, user)
    if group.status != "open":
        raise HTTPException(409, "Жеребьёвка уже прошла")
    try:
        run_draw(db, group)
    except ValueError as e:
        db.rollback()
        raise HTTPException(409, str(e))
    db.commit()
    return {"status": "drawn"}


# ---- после жеребьёвки ----

@router.get("/{group_id}/my-target")
def my_target(group_id: int, db: DB, user: CurrentUser):
    """Кому я дарю. Видно только самому дарителю — организатору в том числе нет."""
    group = get_group_for_member(db, group_id, user)
    pair = db.scalar(select(Assignment).where(Assignment.group_id == group_id, Assignment.giver_id == user.id))
    if not pair:
        raise HTTPException(404, "Жеребьёвка ещё не прошла")
    target = db.get(User, pair.receiver_id)
    sizes = db.scalar(select(Member.sizes).where(Member.group_id == group_id, Member.user_id == target.id))
    wishes = db.scalars(select(Wish).where(Wish.group_id == group_id, Wish.user_id == target.id))
    return {
        "recipient": public_user(target),
        "sizes": sizes,
        "wishlist": [wish_json(w) for w in wishes],
        "budget": group.budget,
        "currency": group.currency,
        "bought": pair.bought,
    }


@router.get("/{group_id}/status")
def my_status(group_id: int, db: DB, user: CurrentUser):
    get_group_for_member(db, group_id, user)
    giving = db.scalar(select(Assignment).where(Assignment.group_id == group_id, Assignment.giver_id == user.id))
    receiving = db.scalar(select(Assignment).where(Assignment.group_id == group_id, Assignment.receiver_id == user.id))
    if not giving or not receiving:
        raise HTTPException(404, "Жеребьёвка ещё не прошла")
    return {"bought": giving.bought, "received": receiving.received}


@router.patch("/{group_id}/status")
def update_status(group_id: int, data: StatusIn, db: DB, user: CurrentUser):
    get_group_for_member(db, group_id, user)
    if data.kind == "bought":
        condition = Assignment.giver_id == user.id
    else:
        condition = Assignment.receiver_id == user.id
    pair = db.scalar(select(Assignment).where(Assignment.group_id == group_id, condition))
    if not pair:
        raise HTTPException(404, "Жеребьёвка ещё не прошла")
    setattr(pair, data.kind, data.value)
    db.commit()
    return {"kind": data.kind, "value": data.value}


@router.get("/{group_id}/progress")
def progress(group_id: int, db: DB, user: CurrentUser):
    """Общий прогресс для организатора — только цифры, без имён пар."""
    group = get_group_for_member(db, group_id, user)
    require_owner(group, user)
    pairs = db.scalars(select(Assignment).where(Assignment.group_id == group_id)).all()
    return {
        "total": len(pairs),
        "bought": sum(p.bought for p in pairs),
        "received": sum(p.received for p in pairs),
    }


@router.post("/{group_id}/reveal")
def reveal(group_id: int, db: DB, user: CurrentUser):
    group = get_group_for_member(db, group_id, user, lock=True)
    require_owner(group, user)
    if group.status != "drawn":
        raise HTTPException(409, "Сначала нужна жеребьёвка")
    if today() < group.gift_date:
        raise HTTPException(409, "Раскрыть пары можно в день вручения")
    group.status = "revealed"
    db.commit()
    return {"status": "revealed"}


@router.get("/{group_id}/reveal")
def revealed_pairs(group_id: int, db: DB, user: CurrentUser):
    group = get_group_for_member(db, group_id, user)
    if group.status != "revealed":
        raise HTTPException(403, "Пары ещё не раскрыты")
    pairs = db.scalars(select(Assignment).where(Assignment.group_id == group_id))
    return [{"giver": public_user(db.get(User, p.giver_id)), "recipient": public_user(db.get(User, p.receiver_id))} for p in pairs]
