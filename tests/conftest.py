import os
import tempfile
from pathlib import Path

import pytest

_tmp = tempfile.mkdtemp()
test_database = os.environ.get("TEST_DATABASE_URL")
if test_database:
    from sqlalchemy.engine import make_url
    parsed = make_url(test_database)
    if not parsed.drivername.startswith("postgresql") or parsed.database != "santa_test":
        raise RuntimeError("TEST_DATABASE_URL must use a dedicated PostgreSQL database named santa_test")
os.environ["DATABASE_URL"] = test_database or ("sqlite:///" + (Path(_tmp) / "test.db").as_posix())
os.environ["JWT_SECRET"] = "test-secret-test-secret-test-secret-123"

from fastapi.testclient import TestClient  # noqa: E402

from app import auth  # noqa: E402
from app.db import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    auth._attempts.clear()
    with TestClient(app) as c:
        yield c
