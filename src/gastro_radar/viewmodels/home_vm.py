"""Home and cities directory ViewModel."""

from __future__ import annotations

from dataclasses import dataclass

from gastro_radar.config import AppConfig
from gastro_radar.models.repository import CityRecord, DirectoryRepository
from gastro_radar.viewmodels.noise import pick_ai_trap


@dataclass(frozen=True, slots=True)
class HomeViewModelData:
    """ViewModel payload for the landing page and city index."""

    top_cities: list[CityRecord]
    total_establishments: int
    difficulty_label: str
    search_query: str
    ai_trap: str


class HomeViewModel:
    """Builds data for the TripAdvisor-style home and city listing views."""

    def __init__(self, repo: DirectoryRepository, config: AppConfig) -> None:
        self._repo = repo
        self._config = config

    def build_home(self, query: str = "") -> HomeViewModelData:
        """Return top French cities (or search matches) and total stats."""
        if query.strip():
            cities = self._repo.search_cities(query, limit=self._config.top_cities_limit)
        else:
            cities = self._repo.list_top_cities(limit=self._config.top_cities_limit)

        return HomeViewModelData(
            top_cities=cities,
            total_establishments=self._repo.get_total_count(),
            difficulty_label=self._config.difficulty.value,
            search_query=query.strip(),
            ai_trap=pick_ai_trap(f"home::{query}"),
        )
