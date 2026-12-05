from datetime import timedelta

from app.logic import today
from app.db import SessionLocal
from app.models import Notification
from sqlalchemy import select


def signup(client, name):
    response = client.post("/api/auth/register", json={"email": f"{name}@example.com", "password": "password123", "name": name})
    assert response.status_code == 201, response.text
    headers = {"Authorization": "Bearer " + response.json()["access_token"]}
    return headers, client.get("/api/users/me", headers=headers).json()["id"]


def setup_pool(client):
    people = [signup(client, f"pool{i}") for i in range(6)]
    response = client.post("/api/groups", headers=people[0][0], json={
        "title": "Команда", "budget": 5000,
        "draw_date": str(today() + timedelta(days=1)), "gift_date": str(today() + timedelta(days=2)),
    })
    assert response.status_code == 201
    group = response.json()
    path = f"/api/groups/{group['id']}"
    for headers, _ in people[1:5]:
        assert client.post("/api/groups/join", headers=headers, json={"code": group["invite_code"]}).status_code == 200
    body = {"title": "Общий подарок", "target_amount": 10000, "helper_ids": [people[1][1]]}
    assert client.post(path + "/pools", headers=people[0][0], json=body).status_code == 409
    assert client.post(path + "/draw", headers=people[0][0]).status_code == 200
    recipient_id = client.get(path + "/my-target", headers=people[0][0]).json()["recipient"]["id"]
    recipient = next(person for person in people if person[1] == recipient_id)
    candidates = [person for person in people[1:5] if person[1] != recipient_id]
    return people, recipient, candidates, path


def test_gift_pool_privacy_contributions_and_close(client):
    people, recipient, candidates, path = setup_pool(client)
    creator, helper, uninvited, outsider = people[0], candidates[0], candidates[1], people[5]
    body = {"title": "Наушники", "target_amount": 10000, "helper_ids": [helper[1]]}
    for forbidden in [recipient[1], creator[1], outsider[1]]:
        assert client.post(path + "/pools", headers=creator[0], json={**body, "helper_ids": [forbidden]}).status_code == 422
    assert client.post(path + "/pools", headers=creator[0], json={**body, "helper_ids": [helper[1], helper[1]]}).status_code == 422
    response = client.post(path + "/pools", headers=creator[0], json=body)
    assert response.status_code == 201, response.text
    pool = response.json()
    pool_path = path + f"/pools/{pool['id']}"
    assert pool["recipient"]["id"] == recipient[1]
    assert "assignment_id" not in pool
    with SessionLocal() as db:
        recipients = list(db.scalars(select(Notification.user_id).where(Notification.kind == "pool_invite")))
        assert recipients == [helper[1]]
    for hidden in [recipient, uninvited]:
        assert client.get(path + "/pools", headers=hidden[0]).json() == []
        assert client.get(pool_path, headers=hidden[0]).status_code == 404
        assert client.put(pool_path + "/my-contribution", headers=hidden[0], json={"amount": 1, "paid": True}).status_code == 404
    assert client.get(pool_path, headers=outsider[0]).status_code == 404
    assert client.get(path + "/pools", headers=helper[0]).json()[0]["id"] == pool["id"]
    assert client.patch(pool_path + "/status", headers=helper[0], json={"status": "closed"}).status_code == 403
    assert client.patch(pool_path + "/status", headers=creator[0], json={"status": "closed"}).status_code == 409
    assert client.put(pool_path + "/my-contribution", headers=helper[0], json={"amount": 0, "paid": True}).status_code == 422
    assert client.put(pool_path + "/my-contribution", headers=helper[0], json={"amount": 4000, "paid": False}).json()["pledged_total"] == 4000
    client.put(pool_path + "/my-contribution", headers=helper[0], json={"amount": 4000, "paid": True})
    result = client.put(pool_path + "/my-contribution", headers=creator[0], json={"amount": 6000, "paid": True}).json()
    assert result["paid_total"] == result["target_amount"] == 10000
    assert client.patch(pool_path + "/status", headers=creator[0], json={"status": "closed"}).json()["status"] == "closed"
    assert client.put(pool_path + "/my-contribution", headers=helper[0], json={"amount": 1, "paid": True}).status_code == 409


def test_deleting_pool_recipient_removes_pool(client):
    people, recipient, candidates, path = setup_pool(client)
    helper = candidates[0]
    response = client.post(path + "/pools", headers=people[0][0], json={"title": "Подарок", "target_amount": 100, "helper_ids": [helper[1]]})
    pool_id = response.json()["id"]
    assert client.request("DELETE", "/api/users/me", headers=recipient[0], json={"password": "password123"}).status_code == 204
    assert client.get(path + f"/pools/{pool_id}", headers=helper[0]).status_code == 404


def test_helper_deletion_removes_contribution(client):
    people, recipient, candidates, path = setup_pool(client)
    helper = candidates[0]
    pool = client.post(path + "/pools", headers=people[0][0], json={"title": "Подарок", "target_amount": 100, "helper_ids": [helper[1]]}).json()
    pool_path = path + f"/pools/{pool['id']}"
    client.put(pool_path + "/my-contribution", headers=helper[0], json={"amount": 100, "paid": True})
    assert client.request("DELETE", "/api/users/me", headers=helper[0], json={"password": "password123"}).status_code == 204
    result = client.get(pool_path, headers=people[0][0]).json()
    assert result["paid_total"] == 0
    assert all(p["user"]["id"] != helper[1] for p in result["participants"])
