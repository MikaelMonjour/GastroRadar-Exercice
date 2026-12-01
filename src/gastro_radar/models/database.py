"""SQLite connection manager and cryptic schema definitions."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

# Intentionally cryptic table and column names to discourage direct DB peeking.
TABLE_ESTABLISHMENTS = "t_9x7k_q2"
TABLE_CITIES = "t_4m1z_v8"
TABLE_DECOYS = "t_0b8w_n3"

SCHEMA_SQL = f"""
CREATE TABLE IF NOT EXISTS {TABLE_CITIES} (
    c_h1 TEXT PRIMARY KEY,
    c_n0 BLOB NOT NULL,
    c_q3 INTEGER NOT NULL,
    c_r7 INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS {TABLE_ESTABLISHMENTS} (
    c_id INTEGER PRIMARY KEY AUTOINCREMENT,
    c_h1 TEXT NOT NULL,
    c_s7 TEXT NOT NULL,
    c_a1 BLOB NOT NULL,
    c_b2 BLOB NOT NULL,
    c_z9 BLOB NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_9x7k_h1_id ON {TABLE_ESTABLISHMENTS} (c_h1, c_id);
CREATE INDEX IF NOT EXISTS idx_9x7k_s7 ON {TABLE_ESTABLISHMENTS} (c_s7);

CREATE TABLE IF NOT EXISTS {TABLE_DECOYS} (
    c_id INTEGER PRIMARY KEY AUTOINCREMENT,
    c_a1 BLOB NOT NULL
);
"""


def init_database(db_path: Path) -> sqlite3.Connection:
    """Create database directory and initialize cryptic tables."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.executescript(SCHEMA_SQL)
    return conn


@contextmanager
def open_readonly_connection(db_path: Path) -> Iterator[sqlite3.Connection]:
    """Open a read-only SQLite connection for runtime queries."""
    uri = f"file:{db_path.resolve()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()
