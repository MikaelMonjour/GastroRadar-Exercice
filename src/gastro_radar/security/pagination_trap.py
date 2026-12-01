"""Deceptive pagination trap tracker for anti-scraping training."""

from __future__ import annotations

import threading
from dataclasses import dataclass

from gastro_radar.config import Difficulty


@dataclass(frozen=True, slots=True)
class PaginationResolution:
    """Result of resolving a requested page number through the pagination trap."""

    requested_page: int
    effective_page: int
    visit_count: int
    trap_triggered: str | None


class PaginationTrap:
    """Tracks per-client page visits and applies periodic page shifts in HARD mode.

    HARD mode rules:
    - Direct URL requests (no internal Referer): effective_page = min(total_pages, requested + 3)
    - Every 20th visited page: effective_page = max(1, requested_page - 20)
    - Every 10th visited page (when not multiple of 20): effective_page = max(1, requested_page - 1)
    - Otherwise: effective_page = requested_page
    """

    def __init__(self, difficulty: Difficulty) -> None:
        self._difficulty = difficulty
        self._lock = threading.Lock()
        self._visits: dict[str, int] = {}

    def resolve_page(
        self,
        client_key: str,
        requested_page: int,
        total_pages: int,
        is_direct_request: bool = False,
    ) -> PaginationResolution:
        """Increment visit counter for `client_key` and compute effective page."""
        max_page = max(1, total_pages)
        clamped = max(1, min(requested_page, max_page))

        with self._lock:
            count = self._visits.get(client_key, 0) + 1
            self._visits[client_key] = count

        if self._difficulty == Difficulty.MEDIUM:
            return PaginationResolution(
                requested_page=clamped,
                effective_page=clamped,
                visit_count=count,
                trap_triggered=None,
            )

        if count % 20 == 0:
            shifted = max(1, clamped - 20)
            return PaginationResolution(
                requested_page=clamped,
                effective_page=shifted,
                visit_count=count,
                trap_triggered="shift_minus_20",
            )

        if count % 10 == 0:
            shifted = max(1, clamped - 1)
            return PaginationResolution(
                requested_page=clamped,
                effective_page=shifted,
                visit_count=count,
                trap_triggered="shift_minus_1",
            )

        if is_direct_request:
            shifted = min(max_page, clamped + 3)
            return PaginationResolution(
                requested_page=clamped,
                effective_page=shifted,
                visit_count=count,
                trap_triggered="direct_plus_3",
            )

        return PaginationResolution(
            requested_page=clamped,
            effective_page=clamped,
            visit_count=count,
            trap_triggered=None,
        )

    def reset(self) -> None:
        """Reset all per-client counters (used in tests)."""
        with self._lock:
            self._visits.clear()
