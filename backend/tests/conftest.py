"""Test fixtures.

Everything here runs fully offline: we point the app at an isolated temp SQLite
DB and force the Groq key empty *before* importing any app module, so no test
ever reaches the network or the user's real key.
"""
import os
import pathlib
import tempfile

# --- isolate the environment BEFORE importing app modules -------------------
_db_path = pathlib.Path(tempfile.mkdtemp()) / "test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_db_path.as_posix()}"
os.environ["GROQ_API_KEY"] = ""  # force llm_enabled False -> no network in tests

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import SessionLocal, init_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import HCP  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _seed_db():
    """Create the schema once and seed two HCPs the tests rely on."""
    init_db()
    db = SessionLocal()
    try:
        if db.query(HCP).count() == 0:
            db.add_all(
                [
                    HCP(name="Dr. Meera Nair", specialty="Cardiology", segment="A"),
                    HCP(name="Dr. Rajesh Iyer", specialty="Endocrinology", segment="A"),
                ]
            )
            db.commit()
    finally:
        db.close()
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c
