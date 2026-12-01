"""Repository reading and decrypting restaurant, city, and decoy records."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gastro_radar.crypto import CryptoBox
from gastro_radar.models.database import (
    TABLE_CITIES,
    TABLE_DECOYS,
    TABLE_ESTABLISHMENTS,
    open_readonly_connection,
)


@dataclass(frozen=True, slots=True)
class CityRecord:
    """Decrypted city summary."""

    name: str
    slug: str
    count: int
    department: str
    region: str


@dataclass(frozen=True, slots=True)
class EstablishmentRecord:
    """Decrypted establishment record (restaurant or decoy)."""

    record_id: int
    siret: str
    name: str
    address: str
    postal_code: str
    city: str
    city_slug: str
    naf_code: str
    category: str
    phone: str
    rating: float
    review_count: int
    price_range: str
    cuisine: str
    opening_hours: str
    website: str
    coordinates: str
    is_restaurant: bool = True
    extra: dict[str, Any] | None = None


class DirectoryRepository:
    """Data access layer over the encrypted SQLite store."""

    def __init__(self, db_path: Path, crypto: CryptoBox) -> None:
        self._db_path = db_path
        self._crypto = crypto

    def list_top_cities(self, limit: int = 30) -> list[CityRecord]:
        """Return top French cities ordered by establishment count descending."""
        with open_readonly_connection(self._db_path) as conn:
            rows = conn.execute(
                f"SELECT c_n0, c_q3 FROM {TABLE_CITIES} ORDER BY c_q3 DESC LIMIT ?",
                (limit,),
            ).fetchall()

        cities: list[CityRecord] = []
        for row in rows:
            meta = self._crypto.decrypt_json(row["c_n0"])
            cities.append(
                CityRecord(
                    name=meta["name"],
                    slug=meta["slug"],
                    count=int(row["c_q3"]),
                    department=meta.get("department", ""),
                    region=meta.get("region", ""),
                )
            )
        return cities

    def search_cities(self, query: str, limit: int = 50) -> list[CityRecord]:
        """Search cities by substring (scans city metadata table, fast for ~35k rows)."""
        needle = query.strip().lower()
        if not needle:
            return self.list_top_cities(limit=limit)

        with open_readonly_connection(self._db_path) as conn:
            rows = conn.execute(
                f"SELECT c_n0, c_q3 FROM {TABLE_CITIES} ORDER BY c_q3 DESC",
            ).fetchall()

        matches: list[CityRecord] = []
        for row in rows:
            meta = self._crypto.decrypt_json(row["c_n0"])
            if needle in meta["name"].lower() or needle in meta["slug"]:
                matches.append(
                    CityRecord(
                        name=meta["name"],
                        slug=meta["slug"],
                        count=int(row["c_q3"]),
                        department=meta.get("department", ""),
                        region=meta.get("region", ""),
                    )
                )
                if len(matches) >= limit:
                    break
        return matches

    def get_city_by_slug(self, slug: str) -> CityRecord | None:
        """Fetch a single city by its URL slug using the HMAC index."""
        city_hash = self._crypto.hash_key(slug)
        with open_readonly_connection(self._db_path) as conn:
            row = conn.execute(
                f"SELECT c_n0, c_q3 FROM {TABLE_CITIES} WHERE c_h1 = ?",
                (city_hash,),
            ).fetchone()
        if row is None:
            return None
        meta = self._crypto.decrypt_json(row["c_n0"])
        return CityRecord(
            name=meta["name"],
            slug=meta["slug"],
            count=int(row["c_q3"]),
            department=meta.get("department", ""),
            region=meta.get("region", ""),
        )

    def get_establishments_page(
        self,
        city_slug: str,
        page: int,
        page_size: int,
    ) -> list[EstablishmentRecord]:
        """Return a decrypted page of real establishments for a city."""
        city_hash = self._crypto.hash_key(city_slug)
        offset = max(0, (page - 1) * page_size)
        with open_readonly_connection(self._db_path) as conn:
            rows = conn.execute(
                f"""
                SELECT c_id, c_a1, c_b2
                FROM {TABLE_ESTABLISHMENTS}
                WHERE c_h1 = ?
                ORDER BY c_id ASC
                LIMIT ? OFFSET ?
                """,
                (city_hash, page_size, offset),
            ).fetchall()

        results: list[EstablishmentRecord] = []
        for row in rows:
            core = self._crypto.decrypt_json(row["c_a1"])
            synth = self._crypto.decrypt_json(row["c_b2"])
            results.append(
                EstablishmentRecord(
                    record_id=int(row["c_id"]),
                    siret=core["siret"],
                    name=core["name"],
                    address=core["address"],
                    postal_code=core["postal_code"],
                    city=core["city"],
                    city_slug=core["city_slug"],
                    naf_code=core["naf_code"],
                    category=core["category"],
                    phone=synth["phone"],
                    rating=float(synth["rating"]),
                    review_count=int(synth["review_count"]),
                    price_range=synth["price_range"],
                    cuisine=synth["cuisine"],
                    opening_hours=synth["opening_hours"],
                    website=synth["website"],
                    coordinates=core.get("coordinates", ""),
                    is_restaurant=True,
                )
            )
        return results

    def get_establishment_detail(self, record_id: int) -> EstablishmentRecord | None:
        """Fetch full decrypted establishment details including all Sirene fields."""
        with open_readonly_connection(self._db_path) as conn:
            row = conn.execute(
                f"SELECT c_id, c_a1, c_b2, c_z9 FROM {TABLE_ESTABLISHMENTS} WHERE c_id = ?",
                (record_id,),
            ).fetchone()
        if row is None:
            return None
        core = self._crypto.decrypt_json(row["c_a1"])
        synth = self._crypto.decrypt_json(row["c_b2"])
        raw_sirene = self._crypto.decrypt_json(row["c_z9"])
        return EstablishmentRecord(
            record_id=int(row["c_id"]),
            siret=core["siret"],
            name=core["name"],
            address=core["address"],
            postal_code=core["postal_code"],
            city=core["city"],
            city_slug=core["city_slug"],
            naf_code=core["naf_code"],
            category=core["category"],
            phone=synth["phone"],
            rating=float(synth["rating"]),
            review_count=int(synth["review_count"]),
            price_range=synth["price_range"],
            cuisine=synth["cuisine"],
            opening_hours=synth["opening_hours"],
            website=synth["website"],
            coordinates=core.get("coordinates", ""),
            is_restaurant=True,
            extra=raw_sirene,
        )

    def get_decoy_for_page(
        self,
        city: CityRecord,
        page: int,
    ) -> EstablishmentRecord:
        """Pick a deterministic non-restaurant decoy tailored to the city and page."""
        with open_readonly_connection(self._db_path) as conn:
            total_decoys = int(
                conn.execute(f"SELECT COUNT(*) FROM {TABLE_DECOYS}").fetchone()[0]
            )
            if total_decoys == 0:
                return EstablishmentRecord(
                    record_id=-page,
                    siret="00000000000000",
                    name=f"Garage Auto Express {city.name}",
                    address="12 Avenue de la Mécanique",
                    postal_code="00000",
                    city=city.name,
                    city_slug=city.slug,
                    naf_code="45.20A",
                    category="Entretien et réparation de véhicules automobiles",
                    phone="01 99 00 00 00",
                    rating=4.1,
                    review_count=19,
                    price_range="€€",
                    cuisine="Mécanique générale",
                    opening_hours="Lun-Sam 08:00-18:00",
                    website="https://garage-express.invalid",
                    coordinates="",
                    is_restaurant=False,
                )

            idx = (sum(ord(ch) for ch in city.slug) + page * 7) % total_decoys
            row = conn.execute(
                f"SELECT c_id, c_a1 FROM {TABLE_DECOYS} LIMIT 1 OFFSET ?",
                (idx,),
            ).fetchone()

        data = self._crypto.decrypt_json(row["c_a1"])
        return EstablishmentRecord(
            record_id=-(int(row["c_id"]) * 1000 + page),
            siret=data["siret"],
            name=f"{data['name']} — {city.name}",
            address=data["address"],
            postal_code=data["postal_code"],
            city=city.name,
            city_slug=city.slug,
            naf_code=data["naf_code"],
            category=data["category"],
            phone=data["phone"],
            rating=float(data["rating"]),
            review_count=int(data["review_count"]),
            price_range=data["price_range"],
            cuisine=data["cuisine"],
            opening_hours=data["opening_hours"],
            website=data["website"],
            coordinates="",
            is_restaurant=False,
        )

    def get_total_count(self) -> int:
        """Return total number of stored establishments."""
        with open_readonly_connection(self._db_path) as conn:
            return int(
                conn.execute(f"SELECT COUNT(*) FROM {TABLE_ESTABLISHMENTS}").fetchone()[0]
            )
