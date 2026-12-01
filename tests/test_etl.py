"""Tests for encrypted SQLite ETL and cryptic schema."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from gastro_radar.config import DEFAULT_SECRET
from gastro_radar.crypto import CryptoBox
from gastro_radar.models.database import TABLE_CITIES, TABLE_DECOYS, TABLE_ESTABLISHMENTS
from gastro_radar.models.repository import DirectoryRepository


def test_sqlite_schema_is_cryptic_and_encrypted(sample_db: Path) -> None:
    conn = sqlite3.connect(str(sample_db))
    tables = {
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    }
    assert {TABLE_CITIES, TABLE_ESTABLISHMENTS, TABLE_DECOYS}.issubset(tables)
    assert "restaurants" not in tables
    assert "cities" not in tables

    raw_row = conn.execute(
        f"SELECT c_a1, c_b2, c_z9 FROM {TABLE_ESTABLISHMENTS} LIMIT 1"
    ).fetchone()
    conn.close()

    # Raw SQLite values must be encrypted tokens, never plaintext city or restaurant names.
    for blob in raw_row:
        assert isinstance(blob, bytes)
        assert b"LYON" not in blob
        assert b"Bouchon" not in blob


def test_repository_decrypts_all_rows_and_decoys(sample_db: Path) -> None:
    repo = DirectoryRepository(sample_db, CryptoBox(DEFAULT_SECRET))
    assert repo.get_total_count() == 60

    top_cities = repo.list_top_cities(limit=10)
    assert [c.slug for c in top_cities] == ["lyon", "paris"]
    assert top_cities[0].count == 50
    assert top_cities[1].count == 10

    lyon = repo.get_city_by_slug("lyon")
    assert lyon is not None
    page1 = repo.get_establishments_page("lyon", page=1, page_size=10)
    assert len(page1) == 10
    assert page1[0].name == "Bouchon Lyonnais 1"

    decoy = repo.get_decoy_for_page(lyon, page=1)
    assert decoy.is_restaurant is False
    assert not decoy.naf_code.startswith("56.")
