from sqlalchemy import func, select

from app import seed
from app.db import SessionLocal
from app.models import Assignment, Exclusion, Group


def counts():
    with SessionLocal() as db:
        groups = {g.title: g.status for g in db.scalars(select(Group))}
        return groups, db.scalar(select(func.count()).select_from(Assignment)), db.scalar(select(func.count()).select_from(Exclusion))


def test_seed_is_idempotent_and_resettable(client):
    seed.main()
    seed.main()
    assert counts() == ({seed.OFFICE: "open", seed.FAMILY: "drawn"}, 5, 2)
    seed.main(reset=True)
    assert counts() == ({seed.OFFICE: "open", seed.FAMILY: "drawn"}, 5, 2)
    r = client.post("/api/auth/login", json={"email": "dana@demo.kz", "password": seed.PASSWORD})
    assert r.status_code == 200
    headers = {"Authorization": "Bearer " + r.json()["access_token"]}
    family = next(g for g in client.get("/api/groups", headers=headers).json() if g["title"] == seed.FAMILY)
    assert client.get(f"/api/groups/{family['id']}/my-target", headers=headers).status_code == 200
