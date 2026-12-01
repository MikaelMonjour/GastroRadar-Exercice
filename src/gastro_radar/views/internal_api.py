"""Undocumented internal API consumed by the frontend JS loader."""

from __future__ import annotations

from flask import Blueprint, Response, current_app, jsonify, request

from gastro_radar.config import AppConfig
from gastro_radar.security.fingerprint import inspect_api_request
from gastro_radar.viewmodels.city_vm import CityViewModel
from gastro_radar.viewmodels.payload_vm import build_internal_api_response

api_bp = Blueprint("internal_api", __name__)


@api_bp.route("/api/_v0/x/pulse/<city_slug>", methods=["GET"])
def city_pulse_batch(city_slug: str) -> tuple[Response, int] | Response:
    """Return the JS-hydrated batch of cards (plain in MEDIUM, obfuscated in HARD)."""
    config: AppConfig = current_app.config["GASTRO_CONFIG"]
    fp_check = inspect_api_request(request, city_slug=city_slug, difficulty=config.difficulty)
    if not fp_check.ok:
        return (
            jsonify(
                {
                    "error": "access_denied",
                    "code": fp_check.reason,
                    "hint": "Inspect browser headers and client telemetry.",
                }
            ),
            403,
        )

    city_vm: CityViewModel = current_app.config["CITY_VM"]
    city = city_vm.get_city(city_slug)
    if city is None:
        return jsonify({"error": "not_found"}), 404

    raw_page = request.args.get("p", "1")
    raw_eff = request.args.get("e", raw_page)
    try:
        requested_page = max(1, int(raw_page))
        effective_page = max(1, int(raw_eff))
    except ValueError:
        requested_page = 1
        effective_page = 1

    total_pages = city_vm.total_pages_for_city(city)
    effective_page = min(effective_page, total_pages)
    items = city_vm.build_js_batch(city=city, effective_page=effective_page)
    nonce = request.headers.get("X-Gastro-Nonce", "med-nonce")

    payload = build_internal_api_response(
        city_slug=city.slug,
        requested_page=requested_page,
        effective_page=effective_page,
        total_pages=total_pages,
        items=items,
        difficulty=config.difficulty,
        nonce=nonce,
    )
    return jsonify(payload)
