import secrets

from fastapi import APIRouter, HTTPException
from sqlalchemy import delete, func, or_, select
from sqlalchemy.exc import IntegrityError

from .. import ai, config
from ..auth import CurrentUser, rate_limit
from ..logic import auto_draw, get_group_for_member, notify, require_owner, run_draw, today
from ..marketplaces import search_links
from ..models import Assignment, DeliveryAddress, Exclusion, Group, Member, Message, User, Wish
from ..schemas import DeliveryIn, ExclusionIn, GroupIn, JoinIn, MemberProfileIn, RemindIn, SendGiftIn, StatusIn
from .deps import DB
from .users import public_user
from .wishlist import wish_json

router = APIRouter(prefix="/api/groups", tags=["groups"])


def group_json(g: Group, user: User) -> dict:
    return {
        "id": g.id,
        "title": g.title,
        "description": g.description,
        "budget": g.budget,
        "currency": g.currency,
        "draw_date": g.draw_date,
        "gift_date": g.gift_date,
        "status": g.status,
        "role": "organizer" if g.owner_id == user.id else "member",
        "owner_id": g.owner_id,
        "invite_code": g.invite_code,
    }


@router.post("", status_code=201)
def create_group(data: GroupIn, db: DB, user: CurrentUser):
    if data.draw_date <= today():
        raise HTTPException(422, "draw_date_too_early")
    group = Group(
        title=data.title.strip(),
        description=data.description.strip(),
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
        raise HTTPException(404, "invite_not_found")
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
    # Serialize joining with the draw, so a late member cannot be left without a pair.
    group = db.scalar(select(Group).where(Group.invite_code == data.code).with_for_update())
    if not group:
        raise HTTPException(404, "invite_not_found")
    if group.status != "open":
        raise HTTPException(409, "draw_already_done")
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


@router.patch("/{group_id}")
def update_group(group_id: int, data: GroupIn, db: DB, user: CurrentUser):
    group = get_group_for_member(db, group_id, user, lock=True)
    require_owner(group, user)
    if group.status != "open":
        raise HTTPException(409, "draw_already_done")
    if data.draw_date != group.draw_date and data.draw_date <= today():
        raise HTTPException(422, "draw_date_too_early")
    group.title = data.title.strip()
    if "description" in data.model_fields_set:
        group.description = data.description.strip()
    group.budget, group.currency = data.budget, data.currency
    group.draw_date, group.gift_date = data.draw_date, data.gift_date
    db.commit()
    return group_json(group, user)


@router.delete("/{group_id}", status_code=204)
def delete_group(group_id: int, db: DB, user: CurrentUser):
    group = get_group_for_member(db, group_id, user, lock=True)
    require_owner(group, user)
    db.delete(group)
    db.commit()


def remove_open_member(db, group, member_id):
    if group.status != "open":
        raise HTTPException(409, "draw_already_done")
    if member_id == group.owner_id:
        raise HTTPException(409, "owner_cannot_leave")
    member = db.scalar(select(Member).where(Member.group_id == group.id, Member.user_id == member_id))
    if not member:
        raise HTTPException(404, "member_not_found")
    db.execute(delete(Wish).where(Wish.group_id == group.id, Wish.user_id == member_id))
    db.execute(delete(DeliveryAddress).where(DeliveryAddress.group_id == group.id, DeliveryAddress.user_id == member_id))
    db.execute(delete(Exclusion).where(Exclusion.group_id == group.id, or_(Exclusion.giver_id == member_id, Exclusion.receiver_id == member_id)))
    db.delete(member)
    db.commit()


@router.post("/{group_id}/leave", status_code=204)
def leave_group(group_id: int, db: DB, user: CurrentUser):
    group = get_group_for_member(db, group_id, user, lock=True)
    remove_open_member(db, group, user.id)


@router.delete("/{group_id}/members/{member_id}", status_code=204)
def remove_member(group_id: int, member_id: int, db: DB, user: CurrentUser):
    group = get_group_for_member(db, group_id, user, lock=True)
    require_owner(group, user)
    remove_open_member(db, group, member_id)


@router.get("/{group_id}/delivery")
def my_delivery(group_id: int, db: DB, user: CurrentUser):
    get_group_for_member(db, group_id, user)
    address = db.scalar(select(DeliveryAddress).where(DeliveryAddress.group_id == group_id, DeliveryAddress.user_id == user.id))
    return {"city": address.city, "point": address.point, "phone": address.phone, "comment": address.comment} if address else None


@router.put("/{group_id}/delivery")
def save_delivery(group_id: int, data: DeliveryIn, db: DB, user: CurrentUser):
    get_group_for_member(db, group_id, user, lock=True)
    address = db.scalar(select(DeliveryAddress).where(DeliveryAddress.group_id == group_id, DeliveryAddress.user_id == user.id))
    if not address:
        address = DeliveryAddress(group_id=group_id, user_id=user.id)
        db.add(address)
    address.city, address.point, address.phone, address.comment = (v.strip() for v in (data.city, data.point, data.phone, data.comment))
    if not address.city:
        raise HTTPException(422, "city_required")
    db.commit()
    return {"city": address.city, "point": address.point, "phone": address.phone, "comment": address.comment}


@router.get("/{group_id}/delivery/recipient")
def recipient_delivery(group_id: int, db: DB, user: CurrentUser):
    get_group_for_member(db, group_id, user)
    assignment = db.scalar(select(Assignment).where(Assignment.group_id == group_id, Assignment.giver_id == user.id))
    if not assignment:
        raise HTTPException(404, "draw_not_done")
    address = db.scalar(select(DeliveryAddress).where(DeliveryAddress.group_id == group_id, DeliveryAddress.user_id == assignment.receiver_id))
    # Адрес и телефон не раскрываются дарителю; интеграции со службой доставки здесь нет.
    return {"city": address.city} if address else None


@router.post("/{group_id}/delivery/send")
def send_gift(group_id: int, data: SendGiftIn, db: DB, user: CurrentUser):
    """Даритель отмечает отправку: получатель узнаёт об этом в анонимном чате, адрес дарителю не раскрывается."""
    get_group_for_member(db, group_id, user)
    pair = db.scalar(select(Assignment).where(Assignment.group_id == group_id, Assignment.giver_id == user.id))
    if not pair:
        raise HTTPException(404, "draw_not_done")
    if not db.scalar(select(DeliveryAddress.id).where(DeliveryAddress.group_id == group_id, DeliveryAddress.user_id == pair.receiver_id)):
        raise HTTPException(409, "delivery_no_address")
    track = data.track.strip()
    text = "📦 Санта отправил подарок" + (f". Трек-номер: {track}" if track else "")
    db.add(Message(assignment_id=pair.id, sender_role="santa", text=text))
    pair.bought = True
    notify(db, pair.receiver_id, "message")
    db.commit()
    return {"sent": True, "track": track}


@router.post("/{group_id}/remind")
def remind_members(group_id: int, data: RemindIn, db: DB, user: CurrentUser):
    group = get_group_for_member(db, group_id, user, lock=True)
    require_owner(group, user)
    if group.status != "open":
        raise HTTPException(409, "draw_already_done")
    rate_limit(f"remind:{user.id}:{group_id}", limit=5, period=900)
    members = list(db.scalars(select(User).join(Member, Member.user_id == User.id).where(Member.group_id == group_id, User.is_deleted.is_(False), User.id != user.id)))
    if data.member_id is not None:
        members = [member for member in members if member.id == data.member_id]
        if not members:
            raise HTTPException(404, "member_not_found")
    targets = [member for member in members if (member.telegram_id and config.TELEGRAM_BOT_TOKEN) or (member.email and config.SMTP_HOST)]
    if not targets:
        raise HTTPException(409, "no_notification_channel")
    for member in targets:
        notify(db, member.id, "reminder")
    db.commit()
    return {"queued": len(targets)}


@router.get("/{group_id}/me")
def my_member_profile(group_id: int, db: DB, user: CurrentUser):
    get_group_for_member(db, group_id, user)
    member = db.scalar(select(Member).where(Member.group_id == group_id, Member.user_id == user.id))
    return {"sizes": member.sizes, "interests": member.interests}


@router.put("/{group_id}/me")
def update_my_member_profile(group_id: int, data: MemberProfileIn, db: DB, user: CurrentUser):
    """Размеры и интересы для этой группы — их увидит только мой Санта."""
    get_group_for_member(db, group_id, user)
    member = db.scalar(select(Member).where(Member.group_id == group_id, Member.user_id == user.id))
    member.sizes = (data.sizes or "").strip() or None
    member.interests = (data.interests or "").strip() or None
    db.commit()
    return {"sizes": member.sizes, "interests": member.interests}


# ---- исключения и жеребьёвка (только организатор) ----

@router.get("/{group_id}/exclusions")
def list_exclusions(group_id: int, db: DB, user: CurrentUser):
    """Исключения видны всем участникам, чтобы организатор не мог незаметно подстроить жеребьёвку."""
    get_group_for_member(db, group_id, user)
    rows = db.scalars(select(Exclusion).where(Exclusion.group_id == group_id))
    return [{"id": e.id, "giver_id": e.giver_id, "receiver_id": e.receiver_id} for e in rows]


@router.post("/{group_id}/exclusions", status_code=201)
def add_exclusion(group_id: int, data: ExclusionIn, db: DB, user: CurrentUser):
    group = get_group_for_member(db, group_id, user, lock=True)
    require_owner(group, user)
    if group.status != "open":
        raise HTTPException(409, "draw_already_done")
    member_ids = set(db.scalars(select(Member.user_id).where(Member.group_id == group_id)))
    if data.giver_id == data.receiver_id or not {data.giver_id, data.receiver_id} <= member_ids:
        raise HTTPException(422, "pick_two_members")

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
        raise HTTPException(409, "draw_already_done")
    exclusion = db.scalar(select(Exclusion).where(Exclusion.id == exclusion_id, Exclusion.group_id == group_id))
    if not exclusion:
        raise HTTPException(404, "exclusion_not_found")
    db.delete(exclusion)
    db.commit()


@router.post("/{group_id}/draw")
def draw(group_id: int, db: DB, user: CurrentUser):
    group = get_group_for_member(db, group_id, user, lock=True)
    require_owner(group, user)
    if group.status != "open":
        raise HTTPException(409, "draw_already_done")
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
        raise HTTPException(404, "draw_not_done")
    target = db.get(User, pair.receiver_id)
    target_member = db.scalar(select(Member).where(Member.group_id == group_id, Member.user_id == target.id))
    wishes = db.scalars(select(Wish).where(Wish.group_id == group_id, Wish.user_id == target.id))
    return {
        "recipient": public_user(target),
        "sizes": target_member.sizes,
        "interests": target_member.interests,
        "wishlist": [wish_json(w) for w in wishes],
        "budget": group.budget,
        "currency": group.currency,
        "bought": pair.bought,
    }


@router.get("/{group_id}/gift-ideas")
def gift_ideas(group_id: int, db: DB, user: CurrentUser):
    """Идеи подарка от ИИ для моего получателя: по его вишлисту, интересам и бюджету группы."""
    group = get_group_for_member(db, group_id, user)
    pair = db.scalar(select(Assignment).where(Assignment.group_id == group_id, Assignment.giver_id == user.id))
    if not pair:
        raise HTTPException(404, "draw_not_done")
    rate_limit(f"ai:{user.id}", limit=10, period=3600)

    member = db.scalar(select(Member).where(Member.group_id == group_id, Member.user_id == pair.receiver_id))
    wishes = db.scalars(select(Wish).where(Wish.group_id == group_id, Wish.user_id == pair.receiver_id)).all()
    try:
        ideas = ai.suggest_gifts(
            wishes=[w.title + (f" ({w.comment})" if w.comment else "") for w in wishes if not w.is_anti_wish],
            anti_wishes=[w.title for w in wishes if w.is_anti_wish],
            interests=member.interests,
            sizes=member.sizes,
            budget=group.budget,
            currency=group.currency,
            language=user.language,
        )
    except ai.AIUnavailable as e:
        raise HTTPException(503, str(e))
    for idea in ideas:
        query = idea.get("search_query")
        idea["marketplace_links"] = search_links(query) if isinstance(query, str) else {}
    return {"budget": group.budget, "currency": group.currency, "ideas": ideas}


@router.get("/{group_id}/status")
def my_status(group_id: int, db: DB, user: CurrentUser):
    get_group_for_member(db, group_id, user)
    giving = db.scalar(select(Assignment).where(Assignment.group_id == group_id, Assignment.giver_id == user.id))
    receiving = db.scalar(select(Assignment).where(Assignment.group_id == group_id, Assignment.receiver_id == user.id))
    if not giving or not receiving:
        raise HTTPException(404, "draw_not_done")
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
        raise HTTPException(404, "draw_not_done")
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
        raise HTTPException(409, "draw_not_done")
    if today() < group.gift_date:
        raise HTTPException(409, "reveal_not_today")
    group.status = "revealed"
    db.commit()
    return {"status": "revealed"}


@router.get("/{group_id}/reveal")
def revealed_pairs(group_id: int, db: DB, user: CurrentUser):
    group = get_group_for_member(db, group_id, user)
    if group.status != "revealed":
        raise HTTPException(403, "pairs_hidden")
    pairs = db.scalars(select(Assignment).where(Assignment.group_id == group_id))
    return [{"giver": public_user(db.get(User, p.giver_id)), "recipient": public_user(db.get(User, p.receiver_id))} for p in pairs]
