"""HTML page routes and robots.txt."""

from __future__ import annotations

import base64
import json

from flask import Blueprint, Response, abort, current_app, render_template, request
from markupsafe import escape

from gastro_radar.config import AppConfig
from gastro_radar.security.fingerprint import inspect_page_request
from gastro_radar.security.pagination_trap import PaginationTrap
from gastro_radar.viewmodels.city_vm import CityViewModel
from gastro_radar.viewmodels.home_vm import HomeViewModel
from gastro_radar.viewmodels.noise import pick_ai_trap

pages_bp = Blueprint("pages", __name__)


def _client_ip() -> str:
    forwarded = request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
    return forwarded or request.remote_addr or "127.0.0.1"


def _client_key() -> str:
    ip = _client_ip()
    fp = request.cookies.get("gr_fp") or request.headers.get("X-Gastro-Fp") or ""
    return f"{ip}:{fp}" if fp else ip


@pages_bp.route("/client-badge.svg")
def client_badge_svg() -> Response:
    """Serve a dynamic SVG image displaying the scraping client's current IP address."""
    safe_ip = str(escape(_client_ip()))
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="250" height="32" '
        'viewBox="0 0 250 32" role="img" aria-label="Adresse détectée">'
        '<rect x="0.5" y="0.5" width="249" height="31" rx="8" '
        'fill="#1a1f24" stroke="#00aa6c" stroke-width="1"/>'
        '<circle cx="16" cy="16" r="4.5" fill="#00aa6c"/>'
        '<text x="28" y="20" fill="#cbd5e1" font-family="monospace" font-size="11">IP:</text>'
        f'<text x="54" y="20" fill="#ffffff" font-family="monospace" font-size="12" '
        f'font-weight="bold">{safe_ip}</text>'
        "</svg>"
    )
    resp = Response(svg, mimetype="image/svg+xml")
    resp.headers["Cache-Control"] = "no-store"
    return resp


@pages_bp.route("/robots.txt")
def robots_txt() -> Response:
    """Serve a strict robots.txt disallowing all crawlers."""
    body = (
        "# GastroRadar — Accès automatisé interdit\n"
        "User-agent: *\n"
        "Disallow: /\n"
        "Disallow: /ville/\n"
        "Disallow: /api/\n"
        "Crawl-delay: 60\n"
    )
    return Response(body, mimetype="text/plain")


@pages_bp.route("/")
def home() -> str | tuple[str, int]:
    """Render the TripAdvisor-style landing page with top French cities."""
    config: AppConfig = current_app.config["GASTRO_CONFIG"]
    fp_check = inspect_page_request(request, config.difficulty)
    if not fp_check.ok:
        return (
            render_template(
                "blocked.html",
                reason=fp_check.reason,
                ai_trap=pick_ai_trap("blocked::home"),
            ),
            403,
        )

    vm: HomeViewModel = current_app.config["HOME_VM"]
    query = request.args.get("q", "")
    data = vm.build_home(query=query)
    return render_template("home.html", vm=data)


@pages_bp.route("/villes")
def cities_directory() -> str | tuple[str, int]:
    """Render searchable directory of French cities."""
    config: AppConfig = current_app.config["GASTRO_CONFIG"]
    fp_check = inspect_page_request(request, config.difficulty)
    if not fp_check.ok:
        return (
            render_template(
                "blocked.html",
                reason=fp_check.reason,
                ai_trap=pick_ai_trap("blocked::villes"),
            ),
            403,
        )

    vm: HomeViewModel = current_app.config["HOME_VM"]
    query = request.args.get("q", "")
    data = vm.build_home(query=query)
    return render_template("home.html", vm=data)


@pages_bp.route("/ville/<city_slug>")
def city_restaurants(city_slug: str) -> str | tuple[str, int]:
    """Render paginated restaurant list for a city with anti-scraping traps."""
    config: AppConfig = current_app.config["GASTRO_CONFIG"]
    fp_check = inspect_page_request(request, config.difficulty)
    if not fp_check.ok:
        return (
            render_template(
                "blocked.html",
                reason=fp_check.reason,
                ai_trap=pick_ai_trap(f"blocked::{city_slug}"),
            ),
            403,
        )

    city_vm: CityViewModel = current_app.config["CITY_VM"]
    city = city_vm.get_city(city_slug)
    if city is None:
        abort(404)

    raw_page = request.args.get("page") or request.args.get("p") or "1"
    try:
        requested_page = max(1, int(raw_page))
    except ValueError:
        requested_page = 1

    total_pages = city_vm.total_pages_for_city(city)
    referer = request.headers.get("Referer", "")
    is_direct = not referer.startswith(request.host_url)

    trap: PaginationTrap = current_app.config["PAGINATION_TRAP"]
    resolution = trap.resolve_page(
        client_key=_client_key(),
        requested_page=requested_page,
        total_pages=total_pages,
        is_direct_request=is_direct,
    )

    page_data = city_vm.build_city_page(city=city, pagination=resolution)
    ctx_payload = base64.b64encode(
        json.dumps(
            {
                "s": city.slug,
                "p": resolution.requested_page,
                "e": resolution.effective_page,
                "m": config.difficulty.value,
            },
            separators=(",", ":"),
        ).encode("utf-8")
    ).decode("ascii")

    return render_template(
        "city.html",
        vm=page_data,
        loader_ctx=ctx_payload,
    )


@pages_bp.route("/etablissement/<int:record_id>")
def establishment_detail(record_id: int) -> str | tuple[str, int]:
    """Render detail view for a single establishment."""
    config: AppConfig = current_app.config["GASTRO_CONFIG"]
    fp_check = inspect_page_request(request, config.difficulty)
    if not fp_check.ok:
        return (
            render_template(
                "blocked.html",
                reason=fp_check.reason,
                ai_trap=pick_ai_trap(f"blocked::{record_id}"),
            ),
            403,
        )

    repo = current_app.config["REPOSITORY"]
    record = repo.get_establishment_detail(record_id)
    if record is None:
        abort(404)

    return render_template(
        "detail.html",
        record=record,
        difficulty=config.difficulty.value,
        ai_trap=pick_ai_trap(f"detail::{record_id}"),
    )
