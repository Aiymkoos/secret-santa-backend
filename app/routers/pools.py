"""Складчины: записываем взносы, но не проводим платежи."""
from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from ..auth import CurrentUser
from ..logic import get_group_for_member, notify
from ..models import Assignment, GiftPool, Member, PoolContribution, User
from ..schemas import ContributionIn, PoolCreateIn, PoolStatusIn
from .deps import DB
from .users import public_user

router = APIRouter(prefix="/api/groups/{group_id}/pools", tags=["gift-pools"])


def visible_pool(db, group_id, pool_id, user, lock=False):
    group = get_group_for_member(db, group_id, user, lock=lock)
    statement = (
        select(GiftPool)
        .join(PoolContribution, PoolContribution.pool_id == GiftPool.id)
        .join(Assignment, Assignment.id == GiftPool.assignment_id)
        .where(
            GiftPool.id == pool_id,
            GiftPool.group_id == group_id,
            PoolContribution.user_id == user.id,
            Assignment.receiver_id != user.id,
        )
    )
    if lock:
        statement = statement.with_for_update(of=GiftPool)
    pool = db.scalar(statement)
    if not pool:
        raise HTTPException(404, "pool_not_found")
    return group, pool


def pool_json(db, group, pool):
    assignment = db.get(Assignment, pool.assignment_id)
    members = db.execute(
        select(PoolContribution, User)
        .join(User, User.id == PoolContribution.user_id)
        .where(PoolContribution.pool_id == pool.id)
        .order_by(PoolContribution.id)
    ).all()
    return {
        "id": pool.id,
        "title": pool.title,
        "target_amount": pool.target_amount,
        "currency": group.currency,
        "status": pool.status,
        "created_at": pool.created_at,
        "creator": public_user(db.get(User, pool.creator_id)),
        "recipient": public_user(db.get(User, assignment.receiver_id)),
        "pledged_total": sum(contribution.amount for contribution, _ in members),
        "paid_total": sum(contribution.amount for contribution, _ in members if contribution.paid),
        "participants": [
            {"user": public_user(member), "amount": contribution.amount, "paid": contribution.paid}
            for contribution, member in members
        ],
    }


@router.post("", status_code=201)
def create_pool(group_id: int, data: PoolCreateIn, db: DB, user: CurrentUser):
    group = get_group_for_member(db, group_id, user, lock=True)
    if group.status != "drawn":
        raise HTTPException(409, "pool_draw_required")
    assignment = db.scalar(select(Assignment).where(Assignment.group_id == group_id, Assignment.giver_id == user.id))
    if not assignment:
        raise HTTPException(404, "draw_not_done")
    if user.id in data.helper_ids or assignment.receiver_id in data.helper_ids:
        raise HTTPException(422, "pool_invalid_helpers")
    members = set(db.scalars(select(User.id).join(Member, Member.user_id == User.id)
                             .where(Member.group_id == group_id, User.is_deleted.is_(False))))
    if not set(data.helper_ids) <= members:
        raise HTTPException(422, "pool_invalid_helpers")
    title = data.title.strip()
    if not title:
        raise HTTPException(422, "pool_empty_title")
    pool = GiftPool(group_id=group_id, assignment_id=assignment.id, creator_id=user.id,
                    title=title, target_amount=data.target_amount, status="open")
    db.add(pool)
    db.flush()
    for participant_id in [user.id, *data.helper_ids]:
        db.add(PoolContribution(pool_id=pool.id, user_id=participant_id, amount=0, paid=False))
        if participant_id != user.id:
            notify(db, participant_id, "pool_invite")
    db.commit()
    return pool_json(db, group, pool)


@router.get("")
def list_my_pools(group_id: int, db: DB, user: CurrentUser):
    group = get_group_for_member(db, group_id, user)
    rows = db.scalars(select(GiftPool).join(PoolContribution, PoolContribution.pool_id == GiftPool.id)
                      .join(Assignment, Assignment.id == GiftPool.assignment_id)
                      .where(GiftPool.group_id == group_id, PoolContribution.user_id == user.id,
                             Assignment.receiver_id != user.id).order_by(GiftPool.id)).all()
    return [pool_json(db, group, pool) for pool in rows]


@router.get("/{pool_id}")
def get_pool(group_id: int, pool_id: int, db: DB, user: CurrentUser):
    group, pool = visible_pool(db, group_id, pool_id, user)
    return pool_json(db, group, pool)


@router.put("/{pool_id}/my-contribution")
def contribute(group_id: int, pool_id: int, data: ContributionIn, db: DB, user: CurrentUser):
    group, pool = visible_pool(db, group_id, pool_id, user, lock=True)
    if pool.status != "open":
        raise HTTPException(409, "pool_not_open")
    entry = db.scalar(select(PoolContribution).where(PoolContribution.pool_id == pool.id, PoolContribution.user_id == user.id))
    entry.amount, entry.paid = data.amount, data.paid
    db.commit()
    return pool_json(db, group, pool)


@router.patch("/{pool_id}/status")
def update_pool_status(group_id: int, pool_id: int, data: PoolStatusIn, db: DB, user: CurrentUser):
    group, pool = visible_pool(db, group_id, pool_id, user, lock=True)
    if pool.creator_id != user.id:
        raise HTTPException(403, "pool_creator_only")
    if pool.status != "open":
        raise HTTPException(409, "pool_not_open")
    if data.status == "closed":
        amounts = db.scalars(select(PoolContribution.amount).where(PoolContribution.pool_id == pool.id, PoolContribution.paid.is_(True)))
        if sum(amounts) < pool.target_amount:
            raise HTTPException(409, "pool_target_not_met")
    pool.status = data.status
    db.commit()
    return pool_json(db, group, pool)
