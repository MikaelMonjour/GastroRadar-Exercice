"""Flask MVVM application factory for GastroRadar."""

from __future__ import annotations

import time

from flask import Flask, Response, g, jsonify, request

from gastro_radar.config import AppConfig, Difficulty
from gastro_radar.crypto import CryptoBox
from gastro_radar.models.repository import DirectoryRepository
from gastro_radar.security.pagination_trap import PaginationTrap
from gastro_radar.security.rate_limiter import RateLimiter
from gastro_radar.viewmodels.city_vm import CityViewModel
from gastro_radar.viewmodels.home_vm import HomeViewModel
from gastro_radar.views.internal_api import api_bp
from gastro_radar.views.pages import pages_bp

RATE_EXEMPT_PREFIXES = ("/static/", "/robots.txt", "/favicon.ico")


def create_app(config: AppConfig | None = None) -> Flask:
    """Create and wire the Flask MVVM application."""
    cfg = config or AppConfig.from_env()
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )

    crypto = CryptoBox(cfg.secret_seed)
    repo = DirectoryRepository(cfg.db_path, crypto)
    rate_limiter = RateLimiter(cfg)
    pagination_trap = PaginationTrap(cfg.difficulty)
    home_vm = HomeViewModel(repo, cfg)
    city_vm = CityViewModel(repo, cfg)

    app.config["GASTRO_CONFIG"] = cfg
    app.config["CRYPTO"] = crypto
    app.config["REPOSITORY"] = repo
    app.config["RATE_LIMITER"] = rate_limiter
    app.config["PAGINATION_TRAP"] = pagination_trap
    app.config["HOME_VM"] = home_vm
    app.config["CITY_VM"] = city_vm

    @app.before_request
    def _enforce_rate_limit() -> tuple[Response, int] | None:
        if request.path.startswith(RATE_EXEMPT_PREFIXES):
            return None

        ip = request.remote_addr or "127.0.0.1"
        if cfg.difficulty == Difficulty.HARD:
            fp = request.headers.get("X-Gastro-Fp") or request.cookies.get("gr_fp") or ""
            client_key = f"{ip}:{fp}" if fp else ip
        else:
            client_key = ip

        decision = rate_limiter.evaluate(client_key)
        g.rate_decision = decision

        if not decision.allowed:
            resp = jsonify(
                {
                    "error": "too_many_requests",
                    "message": "Trop de requêtes sur la dernière minute (limite: 100/min).",
                    "retry_after": decision.retry_after,
                }
            )
            resp.headers["Retry-After"] = str(decision.retry_after)
            return resp, 429

        if decision.delay_seconds > 0 and not cfg.disable_sleep:
            time.sleep(decision.delay_seconds)

        return None

    @app.after_request
    def _attach_meta_headers(response: Response) -> Response:
        decision = getattr(g, "rate_decision", None)
        if decision is not None:
            response.headers["X-GR-Window-Hits"] = str(decision.requests_in_window)
            response.headers["X-GR-Delay"] = f"{decision.delay_seconds:.3f}"
        response.headers["X-GR-Mode"] = cfg.difficulty.value
        return response

    app.register_blueprint(pages_bp)
    app.register_blueprint(api_bp)
    return app
