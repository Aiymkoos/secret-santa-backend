from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import hashlib
import hmac
from threading import Barrier

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app import auth, config, worker
from app.db import SessionLocal, engine
from app.models import RateLimit
from app.worker import cleanup


def test_sliding_window_and_cleanup(client, monkeypatch):
    now = [1_700_000_000.0]
    monkeypatch.setattr(auth.time, "time", lambda: now[0])
    auth.rate_limit("login:test", limit=2, period=10)
    now[0] += 1
    auth.rate_limit("login:test", limit=2, period=10)
    with pytest.raises(HTTPException) as exc:
        auth.rate_limit("login:test", limit=2, period=10)
    assert exc.value.status_code == 429 and exc.value.detail == "too_many_attempts"
    auth.rate_limit("different-key", limit=2, period=10)
    with SessionLocal() as db:
        rows = db.scalars(select(RateLimit)).all()
        assert len(rows) == 2 and all("login:test" not in row.key for row in rows)
    now[0] += 9
    auth.rate_limit("login:test", limit=2, period=10)  # First attempt expires at the boundary.
    with pytest.raises(HTTPException):
        auth.rate_limit("login:test", limit=2, period=10)
    now[0] += 11
    cleanup()
    with SessionLocal() as db:
        assert db.scalars(select(RateLimit)).all() == []


def test_concurrent_attempts_share_one_window(client):
    def run_round(key):
        barrier = Barrier(8)
        def attempt(_):
            barrier.wait(timeout=15)
            try:
                auth.rate_limit(key, limit=3, period=60)
                return 200
            except HTTPException as exc:
                return exc.status_code
        with ThreadPoolExecutor(max_workers=8) as executor:
            return list(executor.map(attempt, range(8)))

    assert sorted(run_round("new-key")) == [200] * 3 + [429] * 5
    auth.rate_limit("existing-key", limit=3, period=60)
    assert sorted(run_round("existing-key")) == [200] * 2 + [429] * 6
    with SessionLocal() as db:
        assert sorted(len(row.attempts) for row in db.scalars(select(RateLimit))) == [3, 3]


def test_database_failure_does_not_disable_limit(monkeypatch):
    def fail():
        raise RuntimeError("database unavailable")
    monkeypatch.setattr(auth.rate_engine, "connect", fail)
    with pytest.raises(RuntimeError, match="database unavailable"):
        auth.rate_limit("login:test")


def test_limiter_works_when_request_pool_is_exhausted(client):
    assert auth.rate_engine.pool is not engine.pool
    with ExitStack() as stack:
        for _ in range(engine.pool.size() + engine.pool._max_overflow):
            stack.enter_context(engine.connect())
        auth.rate_limit("separate-pool")


def test_cleanup_racing_with_new_attempt_preserves_it(client):
    key = "cleanup-race"
    digest = hmac.new(config.JWT_SECRET.encode(), key.encode(), hashlib.sha256).hexdigest()
    for _ in range(8):
        with SessionLocal() as db:
            row = db.get(RateLimit, digest)
            if row is None:
                db.add(RateLimit(key=digest, attempts=[1.0], expires_at=1.0))
            else:
                row.attempts, row.expires_at = [1.0], 1.0
            db.commit()
        barrier = Barrier(2)
        def clean():
            barrier.wait(timeout=15)
            cleanup()
        def attempt():
            barrier.wait(timeout=15)
            auth.rate_limit(key, limit=3, period=60)
        with ThreadPoolExecutor(max_workers=2) as executor:
            tasks = [executor.submit(clean), executor.submit(attempt)]
            for task in tasks:
                task.result(timeout=30)
        with SessionLocal() as db:
            row = db.get(RateLimit, digest)
            assert row is not None and len(row.attempts) == 1 and row.attempts[0] > 1


def test_limit_cleanup_failure_does_not_interrupt_worker_cleanup(client, monkeypatch, caplog):
    real_session = worker.SessionLocal
    calls = iter([real_session, lambda: (_ for _ in ()).throw(RuntimeError("private detail"))])
    monkeypatch.setattr(worker, "SessionLocal", lambda: next(calls)())
    cleanup()
    assert "RuntimeError" in caplog.text and "private detail" not in caplog.text
