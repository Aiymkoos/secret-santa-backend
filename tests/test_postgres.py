"""Concurrency checks against an explicitly configured dedicated PostgreSQL database."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from datetime import timedelta

import pytest
from sqlalchemy import select

from app.db import SessionLocal, engine
from app.logic import today
from app.models import Assignment, Group, Member

pytestmark = pytest.mark.skipif(engine.dialect.name != "postgresql", reason="requires dedicated PostgreSQL test database")


def signup(client, name):
    r = client.post("/api/auth/register", json={"email": f"{name}@example.com", "password": "password123", "name": name})
    assert r.status_code == 201, r.text
    headers = {"Authorization": "Bearer " + r.json()["access_token"]}
    return headers, client.get("/api/users/me", headers=headers).json()["id"]


def test_join_and_draw_cannot_leave_member_unassigned(client):
    people = [signup(client, f"race{i}") for i in range(4)]
    group = client.post("/api/groups", headers=people[0][0], json={
        "title": "Race", "budget": 5000, "draw_date": str(today() + timedelta(days=1)),
        "gift_date": str(today() + timedelta(days=2)),
    }).json()
    path = f"/api/groups/{group['id']}"
    for headers, _ in people[1:3]:
        assert client.post("/api/groups/join", headers=headers, json={"code": group["invite_code"]}).status_code == 200
    barrier = Barrier(2)
    def draw():
        barrier.wait(timeout=10)
        return client.post(path + "/draw", headers=people[0][0]).status_code
    def join():
        barrier.wait(timeout=10)
        return client.post("/api/groups/join", headers=people[3][0], json={"code": group["invite_code"]}).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        draw_result, join_result = pool.submit(draw), pool.submit(join)
        assert draw_result.result(timeout=20) == 200
        assert join_result.result(timeout=20) in (200, 409)
    with SessionLocal() as db:
        assert db.get(Group, group["id"]).status == "drawn"
        member_ids = set(db.scalars(select(Member.user_id).where(Member.group_id == group["id"])))
        assignments = db.scalars(select(Assignment).where(Assignment.group_id == group["id"])).all()
        assert {a.giver_id for a in assignments} == member_ids == {a.receiver_id for a in assignments}


def test_concurrent_pool_contributions_are_preserved(client):
    people = [signup(client, f"contribution{i}") for i in range(4)]
    group = client.post("/api/groups", headers=people[0][0], json={
        "title": "Pool", "budget": 5000, "draw_date": str(today() + timedelta(days=1)),
        "gift_date": str(today() + timedelta(days=2)),
    }).json()
    path = f"/api/groups/{group['id']}"
    for headers, _ in people[1:]:
        assert client.post("/api/groups/join", headers=headers, json={"code": group["invite_code"]}).status_code == 200
    assert client.post(path + "/draw", headers=people[0][0]).status_code == 200
    recipient_id = client.get(path + "/my-target", headers=people[0][0]).json()["recipient"]["id"]
    helper = next(p for p in people[1:] if p[1] != recipient_id)
    r = client.post(path + "/pools", headers=people[0][0], json={"title": "Gift", "target_amount": 10000, "helper_ids": [helper[1]]})
    assert r.status_code == 201, r.text
    pool_path = path + f"/pools/{r.json()['id']}"
    barrier = Barrier(2)
    def mark(person, amount):
        barrier.wait(timeout=10)
        return client.put(pool_path + "/my-contribution", headers=person[0], json={"amount": amount, "paid": True}).status_code
    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(mark, people[0], 6000)
        second = executor.submit(mark, helper, 4000)
        assert first.result(timeout=20) == second.result(timeout=20) == 200
    assert client.get(pool_path, headers=helper[0]).json()["paid_total"] == 10000
    assert client.patch(pool_path + "/status", headers=people[0][0], json={"status": "closed"}).status_code == 200
