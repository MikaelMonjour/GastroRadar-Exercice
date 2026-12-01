"""Shared pytest fixtures for GastroRadar."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = PROJECT_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_db import build_database  # noqa: E402

from gastro_radar import create_app  # noqa: E402
from gastro_radar.config import AppConfig, Difficulty  # noqa: E402


@pytest.fixture(scope="session")
def sample_db(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Build a small encrypted SQLite DB from synthetic Sirene-shaped CSV rows."""
    tmp_dir = tmp_path_factory.mktemp("gastro_db")
    csv_path = tmp_dir / "sample_sirene.csv"
    db_path = tmp_dir / "sample_store.db"

    fieldnames = [
        "SIRET",
        "Commune de l'établissement",
        "Code postal de l'établissement",
        "Département de l'établissement",
        "Région de l'établissement",
        "Enseigne de l'établissement 1",
        "Adresse de l'établissement",
        "Activité principale de l'établissement",
        "Classe de l'établissement",
        "Géolocalisation de l'établissement",
    ]

    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter=";")
        writer.writeheader()
        # 50 restaurants in Lyon + 10 in Paris so pagination spans multiple pages.
        for i in range(1, 51):
            writer.writerow(
                {
                    "SIRET": f"1000000000{i:04d}",
                    "Commune de l'établissement": "LYON",
                    "Code postal de l'établissement": "69001",
                    "Département de l'établissement": "Rhône",
                    "Région de l'établissement": "Auvergne-Rhône-Alpes",
                    "Enseigne de l'établissement 1": f"Bouchon Lyonnais {i}",
                    "Adresse de l'établissement": f"{i} Rue Mercière",
                    "Activité principale de l'établissement": "56.10A",
                    "Classe de l'établissement": "Restauration traditionnelle",
                    "Géolocalisation de l'établissement": "45.7640, 4.8357",
                }
            )
        for i in range(1, 11):
            writer.writerow(
                {
                    "SIRET": f"2000000000{i:04d}",
                    "Commune de l'établissement": "PARIS",
                    "Code postal de l'établissement": "75001",
                    "Département de l'établissement": "Paris",
                    "Région de l'établissement": "Île-de-France",
                    "Enseigne de l'établissement 1": f"Bistrot Parisien {i}",
                    "Adresse de l'établissement": f"{i} Rue de Rivoli",
                    "Activité principale de l'établissement": "56.10C",
                    "Classe de l'établissement": "Restauration de type rapide",
                    "Géolocalisation de l'établissement": "48.8566, 2.3522",
                }
            )

    build_database(csv_path=csv_path, db_path=db_path)
    return db_path


@pytest.fixture()
def hard_app(sample_db: Path):
    """Flask app configured in HARD mode with sleep disabled for fast testing."""
    cfg = AppConfig.from_env(
        {
            "difficulty": Difficulty.HARD,
            "db_path": sample_db,
            "page_size": 10,
            "disable_sleep": True,
        }
    )
    app = create_app(cfg)
    app.config["TESTING"] = True
    return app


@pytest.fixture()
def medium_app(sample_db: Path):
    """Flask app configured in MEDIUM mode with sleep disabled for fast testing."""
    cfg = AppConfig.from_env(
        {
            "difficulty": Difficulty.MEDIUM,
            "db_path": sample_db,
            "page_size": 10,
            "disable_sleep": True,
        }
    )
    app = create_app(cfg)
    app.config["TESTING"] = True
    return app
