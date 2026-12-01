"""Repository reading and decrypting restaurant, city, and decoy records."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gastro_radar.crypto import CryptoBox
from gastro_radar.models.database import (
    NAF_CATEGORY_MAP,
    OPENING_HOURS,
    PRICE_RANGES,
    TABLE_CITIES,
    TABLE_DECOYS,
    TABLE_ESTABLISHMENTS,
    open_readonly_connection,
)


def _format_phone(digits: str) -> str:
    clean = "".join(ch for ch in digits if ch.isdigit())
    if len(clean) == 10:
        return " ".join(clean[i : i + 2] for i in range(0, 10, 2))
    return digits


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
            meta = self._crypto.decrypt_compact(row["c_n0"])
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
        """Search cities by substring (scans city metadata table, fast for ~23k rows)."""
        needle = query.strip().lower()
        if not needle:
            return self.list_top_cities(limit=limit)

        with open_readonly_connection(self._db_path) as conn:
            rows = conn.execute(
                f"SELECT c_n0, c_q3 FROM {TABLE_CITIES} ORDER BY c_q3 DESC",
            ).fetchall()

        matches: list[CityRecord] = []
        for row in rows:
            meta = self._crypto.decrypt_compact(row["c_n0"])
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
        """Fetch a single city by its URL slug using the integer HMAC index."""
        city_hash = self._crypto.hash_int(slug)
        with open_readonly_connection(self._db_path) as conn:
            row = conn.execute(
                f"SELECT c_n0, c_q3 FROM {TABLE_CITIES} WHERE c_h1 = ?",
                (city_hash,),
            ).fetchone()
        if row is None:
            return None
        meta = self._crypto.decrypt_compact(row["c_n0"])
        return CityRecord(
            name=meta["name"],
            slug=meta["slug"],
            count=int(row["c_q3"]),
            department=meta.get("department", ""),
            region=meta.get("region", ""),
        )

    def _unpack_establishment(
        self,
        record_id: int,
        packed: list[Any],
        city_name: str,
        city_slug: str,
    ) -> EstablishmentRecord:
        siret = str(packed[0])
        naf_code = str(packed[4])
        price_idx = int(packed[9])
        hours_idx = int(packed[11])
        return EstablishmentRecord(
            record_id=record_id,
            siret=siret,
            name=str(packed[1]),
            address=str(packed[2]),
            postal_code=str(packed[3]),
            city=city_name,
            city_slug=city_slug,
            naf_code=naf_code,
            category=NAF_CATEGORY_MAP.get(naf_code, "Restauration"),
            phone=_format_phone(str(packed[6])),
            rating=int(packed[7]) / 10.0,
            review_count=int(packed[8]),
            price_range=PRICE_RANGES[price_idx % len(PRICE_RANGES)],
            cuisine=str(packed[10]),
            opening_hours=OPENING_HOURS[hours_idx % len(OPENING_HOURS)],
            website=f"https://www.table-{siret[-4:]}.invalid",
            coordinates=str(packed[5]),
            is_restaurant=True,
        )

    def get_establishments_page(
        self,
        city_slug: str,
        page: int,
        page_size: int,
    ) -> list[EstablishmentRecord]:
        """Return a decrypted page of real establishments for a city."""
        city_hash = self._crypto.hash_int(city_slug)
        offset = max(0, (page - 1) * page_size)
        with open_readonly_connection(self._db_path) as conn:
            city_row = conn.execute(
                f"SELECT c_n0 FROM {TABLE_CITIES} WHERE c_h1 = ?",
                (city_hash,),
            ).fetchone()
            if city_row is None:
                return []
            city_meta = self._crypto.decrypt_compact(city_row["c_n0"])
            rows = conn.execute(
                f"""
                SELECT c_id, c_p1
                FROM {TABLE_ESTABLISHMENTS}
                WHERE c_h1 = ?
                ORDER BY c_id ASC
                LIMIT ? OFFSET ?
                """,
                (city_hash, page_size, offset),
            ).fetchall()

        return [
            self._unpack_establishment(
                record_id=int(row["c_id"]),
                packed=self._crypto.decrypt_compact(row["c_p1"]),
                city_name=city_meta["name"],
                city_slug=city_meta["slug"],
            )
            for row in rows
        ]

    def get_establishment_detail(self, record_id: int) -> EstablishmentRecord | None:
        """Fetch full decrypted establishment details."""
        with open_readonly_connection(self._db_path) as conn:
            row = conn.execute(
                f"""
                SELECT e.c_id, e.c_p1, c.c_n0
                FROM {TABLE_ESTABLISHMENTS} e
                JOIN {TABLE_CITIES} c ON c.c_h1 = e.c_h1
                WHERE e.c_id = ?
                """,
                (record_id,),
            ).fetchone()
        if row is None:
            return None
        city_meta = self._crypto.decrypt_compact(row["c_n0"])
        packed = self._crypto.decrypt_compact(row["c_p1"])
        return self._unpack_establishment(
            record_id=int(row["c_id"]),
            packed=packed,
            city_name=city_meta["name"],
            city_slug=city_meta["slug"],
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

        data = self._crypto.decrypt_compact(row["c_a1"])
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
