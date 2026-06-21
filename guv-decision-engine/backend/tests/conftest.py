"""conftest.py — pytest fixtures shared across test modules.

The FastAPI app normally holds a single connection to the file DB
in app.state.db.  For tests we point it at a fresh in-memory SQLite
DB and seed it from the JSON files.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

# Make `app` importable when pytest is run from backend/
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Pin the DB to an in-memory SQLite before any app code imports.
os.environ["GUV_DB"] = ":memory:"

from app import db as dbmod  # noqa: E402
from app import seed as seedmod  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_db(monkeypatch):
    """Each test gets a freshly-seeded in-memory DB."""
    conn = dbmod.connect(":memory:")
    dbmod.init_schema(conn)
    seedmod.seed(conn)
    monkeypatch.setattr(app.state, "db", conn, raising=False)
    yield conn
    conn.close()


@pytest.fixture
def client():
    from fastapi.testclient import TestClient
    return TestClient(app)
