"""Sliding-window rate limiter with progressive x1.05 tarpit and 429 cutoff."""

from __future__ import annotations

import threading
import time
from collections import deque
from dataclasses import dataclass

from gastro_radar.config import AppConfig, Difficulty


@dataclass(frozen=True, slots=True)
class RateDecision:
    """Outcome of a rate-limit evaluation for a single request."""

    allowed: bool
    status_code: int
    delay_seconds: float
    requests_in_window: int
    retry_after: int = 0


class RateLimiter:
    """Tracks per-client request timestamps over a rolling 60-second window.

    Rules:
    - <= 10 requests/min: allowed with 0s delay.
    - 11..100 requests/min: allowed with progressive delay growing by x1.05 per request.
    - > 100 requests/min: rejected with HTTP 429.
    """

    def __init__(self, config: AppConfig) -> None:
        self._config = config
        self._lock = threading.Lock()
        self._buckets: dict[str, deque[float]] = {}

    def evaluate(self, client_key: str, now: float | None = None) -> RateDecision:
        """Record a hit for `client_key` and compute delay or 429 decision."""
        ts = time.monotonic() if now is None else now
        cutoff = ts - self._config.rate_window_seconds

        with self._lock:
            bucket = self._buckets.setdefault(client_key, deque())
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            bucket.append(ts)
            count = len(bucket)

        if count > self._config.rate_max_per_min:
            return RateDecision(
                allowed=False,
                status_code=429,
                delay_seconds=0.0,
                requests_in_window=count,
                retry_after=self._config.rate_window_seconds,
            )

        if count <= self._config.rate_ok_per_min:
            return RateDecision(
                allowed=True,
                status_code=200,
                delay_seconds=0.0,
                requests_in_window=count,
            )

        excess = count - self._config.rate_ok_per_min
        if self._config.difficulty == Difficulty.MEDIUM:
            base = self._config.rate_base_delay * 0.4
            cap = min(5.0, self._config.rate_max_delay)
        else:
            base = self._config.rate_base_delay
            cap = self._config.rate_max_delay

        delay = min(cap, base * (self._config.rate_growth_factor ** excess))
        return RateDecision(
            allowed=True,
            status_code=200,
            delay_seconds=round(delay, 3),
            requests_in_window=count,
        )

    def reset(self) -> None:
        """Clear all tracked client windows (used in tests)."""
        with self._lock:
            self._buckets.clear()
