"""City listing ViewModel: pagination, DOM cards, JS hydration split, and traps."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from gastro_radar.config import AppConfig, Difficulty
from gastro_radar.models.repository import CityRecord, DirectoryRepository, EstablishmentRecord
from gastro_radar.security.pagination_trap import PaginationResolution
from gastro_radar.viewmodels.noise import (
    NoisyPhone,
    noisify_address,
    noisify_name,
    obfuscate_phone,
    pick_ai_trap,
)


@dataclass(frozen=True, slots=True)
class RenderedCard:
    """Prepared establishment card for HTML or JS rendering."""

    record_id: int
    siret: str
    display_name: str
    display_address: str
    postal_code: str
    city: str
    naf_code: str
    category: str
    cuisine: str
    rating_display: str
    review_count: int
    price_range: str
    opening_hours: str
    website: str
    phone: NoisyPhone
    is_restaurant: bool
    ai_trap: str


@dataclass(frozen=True, slots=True)
class PageLink:
    """Pagination link item, optionally marked as a hidden trap."""

    label: str
    url: str
    is_current: bool = False
    is_trap: bool = False


@dataclass(frozen=True, slots=True)
class CityPageViewModelData:
    """Complete ViewModel for a paginated city restaurant page."""

    city: CityRecord
    requested_page: int
    effective_page: int
    total_pages: int
    ssr_cards: list[RenderedCard]
    js_card_count: int
    page_links: list[PageLink]
    difficulty: Difficulty
    ai_trap: str
    api_endpoint: str
    trap_triggered: str | None
    show_cat_gif: bool = False


class CityViewModel:
    """Prepares paginated city views with noise, traps, and last-item non-restaurant."""

    def __init__(self, repo: DirectoryRepository, config: AppConfig) -> None:
        self._repo = repo
        self._config = config

    def get_city(self, city_slug: str) -> CityRecord | None:
        """Resolve city metadata by slug."""
        return self._repo.get_city_by_slug(city_slug)

    def total_pages_for_city(self, city: CityRecord) -> int:
        """Compute total pages of real establishments for a city."""
        return max(1, math.ceil(city.count / self._config.page_size))

    def _to_card(self, rec: EstablishmentRecord, page: int, idx: int) -> RenderedCard:
        seed = f"{rec.city_slug}:{page}:{idx}:{rec.siret}"
        rating_fmt = (
            f"{rec.rating:.1f} / 5" if idx % 2 == 0 else f"{rec.rating:.1f}".replace(".", ",") + "★"
        )
        return RenderedCard(
            record_id=rec.record_id,
            siret=rec.siret,
            display_name=noisify_name(rec.name, seed, self._config.difficulty),
            display_address=noisify_address(rec.address, rec.postal_code, rec.city, seed),
            postal_code=rec.postal_code,
            city=rec.city,
            naf_code=rec.naf_code,
            category=rec.category,
            cuisine=rec.cuisine,
            rating_display=rating_fmt,
            review_count=rec.review_count,
            price_range=rec.price_range,
            opening_hours=rec.opening_hours,
            website=rec.website,
            phone=obfuscate_phone(rec.phone, seed, self._config.difficulty),
            is_restaurant=rec.is_restaurant,
            ai_trap=pick_ai_trap(seed),
        )

    def _load_full_page_cards(self, city: CityRecord, effective_page: int) -> list[RenderedCard]:
        real_records = self._repo.get_establishments_page(
            city_slug=city.slug,
            page=effective_page,
            page_size=self._config.page_size,
        )
        decoy = self._repo.get_decoy_for_page(city=city, page=effective_page)
        combined = [*real_records, decoy]
        return [self._to_card(rec, effective_page, i) for i, rec in enumerate(combined)]

    def build_city_page(
        self,
        city: CityRecord,
        pagination: PaginationResolution,
    ) -> CityPageViewModelData:
        """Build HTML ViewModel: first batch SSR, remaining batch hydrated via JS API."""
        total_pages = self.total_pages_for_city(city)
        all_cards = self._load_full_page_cards(city, pagination.effective_page)

        # Render the first portion server-side; keep the second portion (including the
        # last-position non-restaurant) for JS hydration via the undocumented API.
        ssr_split = min(8, max(1, len(all_cards) - 2))
        ssr_cards = all_cards[:ssr_split]
        js_card_count = len(all_cards) - len(ssr_cards)

        shown_page = (
            pagination.effective_page
            if pagination.trap_triggered == "direct_plus_3"
            else pagination.requested_page
        )
        page_links = self._build_pagination_links(
            city_slug=city.slug,
            current=shown_page,
            total_pages=total_pages,
        )

        return CityPageViewModelData(
            city=city,
            requested_page=shown_page,
            effective_page=pagination.effective_page,
            total_pages=total_pages,
            ssr_cards=ssr_cards,
            js_card_count=js_card_count,
            page_links=page_links,
            difficulty=self._config.difficulty,
            ai_trap=pick_ai_trap(f"city::{city.slug}::{pagination.requested_page}"),
            api_endpoint=f"/api/_v0/x/pulse/{city.slug}",
            trap_triggered=pagination.trap_triggered,
            show_cat_gif=(shown_page % 10 == 0),
        )

    def build_js_batch(
        self,
        city: CityRecord,
        effective_page: int,
    ) -> list[dict[str, Any]]:
        """Build the JS-hydrated cards slice (always ending with the non-restaurant)."""
        all_cards = self._load_full_page_cards(city, effective_page)
        ssr_split = min(8, max(1, len(all_cards) - 2))
        js_cards = all_cards[ssr_split:]
        return [
            {
                "id": c.record_id,
                "siret": c.siret,
                "label": c.display_name,
                "loc": c.display_address,
                "cp": c.postal_code,
                "ville": c.city,
                "naf": c.naf_code,
                "cat": c.category,
                "style": c.cuisine,
                "score": c.rating_display,
                "avis": c.review_count,
                "budget": c.price_range,
                "horaires": c.opening_hours,
                "tel_parts": [
                    {"t": text, "h": hidden} for text, hidden in c.phone.html_parts
                ],
                "web": c.website,
                "ai_note": c.ai_trap,
            }
            for c in js_cards
        ]

    def _build_pagination_links(
        self,
        city_slug: str,
        current: int,
        total_pages: int,
    ) -> list[PageLink]:
        links: list[PageLink] = []
        start = max(1, current - 2)
        end = min(total_pages, current + 3)

        if current > 1:
            links.append(
                PageLink(label="‹ Précédent", url=f"/ville/{city_slug}?page={current - 1}")
            )

        for p in range(start, end + 1):
            links.append(
                PageLink(
                    label=str(p),
                    url=f"/ville/{city_slug}?page={p}",
                    is_current=(p == current),
                )
            )

        if current < total_pages:
            # In HARD mode, slip a CSS-hidden decoy "next" link before the real one.
            if self._config.difficulty == Difficulty.HARD:
                trap_target = max(1, current - 5)
                links.append(
                    PageLink(
                        label="Suivant ›",
                        url=f"/ville/{city_slug}?page={trap_target}&ref=nav_alt",
                        is_trap=True,
                    )
                )
            links.append(PageLink(label="Suivant ›", url=f"/ville/{city_slug}?page={current + 1}"))

        return links
