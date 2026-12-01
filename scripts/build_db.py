"""Offline ETL script: ingests 100% of Sirene CSV + Faker fields into encrypted SQLite."""

from __future__ import annotations

import argparse
import csv
import random
import sys
import time
from collections import defaultdict
from pathlib import Path

from faker import Faker

# Allow running directly as `python scripts/build_db.py` without editable install.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from gastro_radar.config import DEFAULT_CSV_PATH, DEFAULT_DB_PATH, DEFAULT_SECRET  # noqa: E402
from gastro_radar.crypto import CryptoBox, slugify_city  # noqa: E402
from gastro_radar.models.database import (  # noqa: E402
    TABLE_CITIES,
    TABLE_DECOYS,
    TABLE_ESTABLISHMENTS,
    init_database,
)

NAF_CUISINE_MAP: dict[str, tuple[str, ...]] = {
    "56.10A": (
        "Cuisine française",
        "Bistrot traditionnel",
        "Brasserie",
        "Gastronomique",
        "Cuisine italienne",
        "Cuisine méditerranéenne",
        "Cuisine asiatique",
    ),
    "56.10B": ("Cafétéria", "Libre-service", "Cantine moderne"),
    "56.10C": ("Restauration rapide", "Burgers artisanaux", "Pizzeria", "Street food", "Crêperie"),
    "56.21Z": ("Traiteur", "Événementiel culinaire"),
    "56.29A": ("Restauration collective", "Cantine"),
    "56.29B": ("Autres services de restauration", "Cuisine du marché"),
    "56.30Z": ("Bar à vins", "Café-Brasserie", "Pub & Tapas", "Salon de thé"),
}

PRICE_RANGES: tuple[str, ...] = ("€", "€€", "€€", "€€€", "€€€€")

OPENING_HOURS: tuple[str, ...] = (
    "Lun-Sam 11:30-14:30, 18:30-22:30",
    "Mar-Dim 12:00-14:30, 19:00-23:00",
    "Tous les jours 11:00-23:00",
    "Lun-Ven 11:45-14:15, 19:00-22:00",
    "Mer-Dim 12:00-22:30",
)

NON_RESTAURANT_TEMPLATES: tuple[tuple[str, str, str, str], ...] = (
    (
        "Garage Mécanique",
        "45.20A",
        "Entretien et réparation de véhicules automobiles",
        "Garage auto",
    ),
    ("Pharmacie Centrale", "47.73Z", "Commerce de détail de produits pharmaceutiques", "Pharmacie"),
    ("Pressing Éclair", "96.01B", "Blanchisserie-teinturerie de détail", "Pressing"),
    ("Cabinet Dentaire", "86.23Z", "Pratique dentaire", "Santé"),
    ("Plomberie Chauffage", "43.22A", "Travaux d'installation d'eau et de gaz", "Artisanat"),
    ("Auto-École Conduite", "85.53Z", "Enseignement de la conduite", "Formation"),
    (
        "Serrurerie Dépannage",
        "43.32B",
        "Travaux de menuiserie métallique et serrurerie",
        "Serrurerie",
    ),
    ("Opticien Lunetterie", "47.78A", "Commerces de détail d'optique", "Optique"),
    ("Agence Immobilière", "68.31Z", "Agences immobilières", "Immobilier"),
    ("Salon de Coiffure", "96.02A", "Coiffure", "Beauté"),
)


def _extract_name(row: dict[str, str]) -> str:
    candidates = (
        row.get("Enseigne de l'établissement 1", ""),
        row.get("Dénomination usuelle de l'établissement", ""),
        row.get("Dénomination de l'unité légale", ""),
        row.get("Dénomination usuelle de l'unité légale 1", ""),
        row.get("Première ligne de l'adressage", ""),
    )
    for value in candidates:
        cleaned = value.strip()
        if cleaned:
            return cleaned
    siret = row.get("SIRET", "").strip()
    return f"Établissement {siret[-5:]}" if siret else "Établissement Inconnu"


def _extract_address(row: dict[str, str]) -> str:
    direct = row.get("Adresse de l'établissement", "").strip()
    if direct:
        return direct
    parts = [
        row.get("Numéro de voie de l'établissement", "").strip(),
        row.get("Indice de répétition de l'établissement", "").strip(),
        row.get("Type de voie de l'établissement", "").strip(),
        row.get("Libellé de la voie de l'établissement", "").strip(),
    ]
    joined = " ".join(p for p in parts if p)
    return joined or "Adresse non renseignée"


def _generate_decoys(faker: Faker, rng: random.Random, count: int = 120) -> list[dict[str, object]]:
    decoys: list[dict[str, object]] = []
    for idx in range(count):
        prefix, naf, category, label = NON_RESTAURANT_TEMPLATES[idx % len(NON_RESTAURANT_TEMPLATES)]
        company_suffix = faker.last_name()
        phone = (
            f"0{rng.randint(1, 5)} {rng.randint(10, 99)} {rng.randint(10, 99)} "
            f"{rng.randint(10, 99)} {rng.randint(10, 99)}"
        )
        decoys.append(
            {
                "siret": f"999000{idx:08d}",
                "name": f"{prefix} {company_suffix}",
                "address": faker.street_address(),
                "postal_code": faker.postcode(),
                "naf_code": naf,
                "category": category,
                "cuisine": label,
                "phone": phone,
                "rating": round(rng.uniform(3.2, 4.9), 1),
                "review_count": rng.randint(5, 180),
                "price_range": rng.choice(("€", "€€")),
                "opening_hours": "Lun-Sam 08:30-18:30",
                "website": f"https://www.{slugify_city(company_suffix)}-services.invalid",
            }
        )
    return decoys


def build_database(
    csv_path: Path,
    db_path: Path,
    secret_seed: str = DEFAULT_SECRET,
    limit: int | None = None,
    batch_size: int = 10_000,
) -> dict[str, int]:
    """Ingest Sirene CSV rows into the encrypted SQLite database."""
    if db_path.exists():
        raise FileExistsError(
            f"Database already exists at {db_path}. Choose a fresh path to avoid overwriting."
        )

    started = time.monotonic()
    crypto = CryptoBox(secret_seed)
    faker = Faker("fr_FR")
    Faker.seed(2026)
    rng = random.Random(2026)

    # Pre-generate deterministic Faker domain words for realistic websites without per-row overhead.
    domain_words = [slugify_city(faker.word()) for _ in range(500)]

    conn = init_database(db_path)
    city_counts: dict[str, int] = defaultdict(int)
    city_meta: dict[str, dict[str, str]] = {}
    batch: list[tuple[str, str, bytes, bytes, bytes]] = []
    inserted = 0

    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=";")
        for row in reader:
            if limit is not None and inserted >= limit:
                break

            raw_city = (row.get("Commune de l'établissement") or "").strip() or "INCONNUE"
            city_slug = slugify_city(raw_city)
            city_hash = crypto.hash_key(city_slug)

            city_counts[city_slug] += 1
            if city_slug not in city_meta:
                city_meta[city_slug] = {
                    "name": raw_city,
                    "slug": city_slug,
                    "department": (row.get("Département de l'établissement") or "").strip(),
                    "region": (row.get("Région de l'établissement") or "").strip(),
                }

            siret = (row.get("SIRET") or "").strip()
            naf_code = (row.get("Activité principale de l'établissement") or "").strip()
            name = _extract_name(row)
            address = _extract_address(row)
            postal_code = (row.get("Code postal de l'établissement") or "").strip()
            category = (
                (row.get("Classe de l'établissement") or "").strip()
                or (row.get("Division de l'établissement") or "").strip()
                or "Restauration"
            )
            coordinates = (row.get("Géolocalisation de l'établissement") or "").strip()

            core_payload = {
                "siret": siret,
                "name": name,
                "address": address,
                "postal_code": postal_code,
                "city": raw_city,
                "city_slug": city_slug,
                "naf_code": naf_code,
                "category": category,
                "coordinates": coordinates,
            }

            cuisines = NAF_CUISINE_MAP.get(naf_code, ("Cuisine française", "Restaurant"))
            phone = (
                f"0{rng.randint(1, 5)} {rng.randint(10, 99)} {rng.randint(10, 99)} "
                f"{rng.randint(10, 99)} {rng.randint(10, 99)}"
            )
            synth_payload = {
                "phone": phone,
                "rating": round(rng.uniform(2.6, 5.0), 1),
                "review_count": rng.randint(3, 620),
                "price_range": rng.choice(PRICE_RANGES),
                "cuisine": rng.choice(cuisines),
                "opening_hours": rng.choice(OPENING_HOURS),
                "website": f"https://www.{rng.choice(domain_words)}-{siret[-4:]}.invalid",
            }

            # Keep all non-empty Sirene fields in encrypted blob so zero source columns are lost.
            raw_non_empty = {k: v for k, v in row.items() if k and v and v.strip()}

            batch.append(
                (
                    city_hash,
                    crypto.hash_key(siret or str(inserted)),
                    crypto.encrypt_json(core_payload),
                    crypto.encrypt_json(synth_payload),
                    crypto.encrypt_json(raw_non_empty),
                )
            )
            inserted += 1

            if len(batch) >= batch_size:
                conn.executemany(
                    f"""
                    INSERT INTO {TABLE_ESTABLISHMENTS} (c_h1, c_s7, c_a1, c_b2, c_z9)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    batch,
                )
                conn.commit()
                batch.clear()
                if inserted % 50_000 == 0:
                    elapsed = time.monotonic() - started
                    print(f"[ETL] Inserted {inserted:,} rows ({elapsed:.1f}s)...", flush=True)

    if batch:
        conn.executemany(
            f"""
            INSERT INTO {TABLE_ESTABLISHMENTS} (c_h1, c_s7, c_a1, c_b2, c_z9)
            VALUES (?, ?, ?, ?, ?)
            """,
            batch,
        )
        conn.commit()
        batch.clear()

    # Insert cryptic city summary table.
    city_rows = [
        (
            crypto.hash_key(slug),
            crypto.encrypt_json(meta),
            city_counts[slug],
            1 if city_counts[slug] >= 500 else 0,
        )
        for slug, meta in city_meta.items()
    ]
    conn.executemany(
        f"INSERT INTO {TABLE_CITIES} (c_h1, c_n0, c_q3, c_r7) VALUES (?, ?, ?, ?)",
        city_rows,
    )

    # Insert non-restaurant decoys.
    decoys = _generate_decoys(faker, rng)
    conn.executemany(
        f"INSERT INTO {TABLE_DECOYS} (c_a1) VALUES (?)",
        [(crypto.encrypt_json(d),) for d in decoys],
    )
    conn.commit()
    conn.close()

    elapsed = time.monotonic() - started
    print(
        f"[ETL] Done: {inserted:,} establishments, {len(city_rows):,} cities, "
        f"{len(decoys)} decoys in {elapsed:.1f}s -> {db_path}",
        flush=True,
    )
    return {
        "establishments": inserted,
        "cities": len(city_rows),
        "decoys": len(decoys),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build encrypted SQLite database from Sirene CSV.")
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV_PATH, help="Source Sirene CSV path")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH, help="Output SQLite DB path")
    parser.add_argument("--limit", type=int, default=None, help="Optional row limit for testing")
    args = parser.parse_args()

    build_database(csv_path=args.csv, db_path=args.db, limit=args.limit)


if __name__ == "__main__":
    main()
