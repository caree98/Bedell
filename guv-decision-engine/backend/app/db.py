"""db.py — SQLite connection helper and schema bootstrap.

The catalog database is a single file.  Tests use a fresh in-memory
DB (`":memory:"`); the app uses the file path from settings.

Schema lives in app/data/schema.sql.  The seed script (app/seed.py)
populates the DB from app/data/fixtures.json and citations.json.
"""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

_SCHEMA = Path(__file__).parent / "data" / "schema.sql"

# Default DB file lives next to the app package.  Override with
# GUV_DB env var (used by tests and by ops).
DEFAULT_DB_PATH = Path(__file__).parent / "guv.db"


def get_db_path() -> str:
    return os.environ.get("GUV_DB", str(DEFAULT_DB_PATH))


def connect(db_path: str | None = None) -> sqlite3.Connection:
    """Open a connection.  Use ``:memory:`` for tests."""
    path = db_path or get_db_path()
    conn = sqlite3.connect(
        path,
        detect_types=sqlite3.PARSE_DECLTYPES,
        check_same_thread=False,
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    """Create tables if they don't exist.  Idempotent."""
    sql = _SCHEMA.read_text(encoding="utf-8")
    conn.executescript(sql)
    conn.commit()


@contextmanager
def cursor(conn: sqlite3.Connection) -> Iterator[sqlite3.Cursor]:
    cur = conn.cursor()
    try:
        yield cur
    finally:
        cur.close()
