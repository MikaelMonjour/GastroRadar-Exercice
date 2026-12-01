"""User-Agent, custom header, and local FingerprintJS token verification."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from flask import Request

from gastro_radar.config import Difficulty

BOT_UA_MARKERS: tuple[str, ...] = (
    "python-requests",
    "python-urllib",
    "urllib3",
    "curl/",
    "wget/",
    "scrapy",
    "httpie",
    "aiohttp",
    "httpx",
    "go-http-client",
    "java/",
    "libwww-perl",
    "bot",
    "spider",
    "crawler",
    "headlesschrome",
    "phantomjs",
)

API_CLIENT_SALT = "gr-fp-v2-salt"


@dataclass(frozen=True, slots=True)
class FingerprintCheck:
    """Result of validating browser headers and fingerprint tokens."""

    ok: bool
    reason: str
    client_fingerprint: str
    suspicious: bool = False


def compute_api_signature(fp_token: str, nonce: str, city_slug: str) -> str:
    """Compute the expected short SHA-256 signature for the undocumented API."""
    payload = f"{fp_token}:{nonce}:{city_slug}:{API_CLIENT_SALT}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def is_bot_user_agent(user_agent: str) -> bool:
    """Return True when the User-Agent looks like an unmasked scraping client."""
    ua = user_agent.strip().lower()
    if len(ua) < 12:
        return True
    return any(marker in ua for marker in BOT_UA_MARKERS)


def inspect_page_request(request: Request, difficulty: Difficulty) -> FingerprintCheck:
    """Validate User-Agent and browser headers on HTML page routes."""
    ua = request.headers.get("User-Agent", "")
    fp_cookie = request.cookies.get("gr_fp", "") or request.headers.get("X-Gastro-Fp", "")
    accept_lang = request.headers.get("Accept-Language", "")

    bot_ua = is_bot_user_agent(ua)
    missing_lang = not accept_lang.strip()

    if difficulty == Difficulty.MEDIUM:
        # Medium mode warns/flags suspicious clients but does not hard-block HTML.
        return FingerprintCheck(
            ok=True,
            reason="medium_tolerant",
            client_fingerprint=fp_cookie or "anon",
            suspicious=bot_ua or missing_lang,
        )

    # Hard mode rejects obvious script User-Agents on HTML pages.
    if bot_ua:
        return FingerprintCheck(
            ok=False,
            reason="blocked_user_agent",
            client_fingerprint=fp_cookie or "bot",
            suspicious=True,
        )

    return FingerprintCheck(
        ok=True,
        reason="ok",
        client_fingerprint=fp_cookie or "browser-init",
        suspicious=missing_lang or not fp_cookie,
    )


def inspect_api_request(
    request: Request,
    city_slug: str,
    difficulty: Difficulty,
) -> FingerprintCheck:
    """Validate headers, fingerprint, and signature on the undocumented API."""
    ua = request.headers.get("User-Agent", "")
    fp_token = request.headers.get("X-Gastro-Fp", "") or request.cookies.get("gr_fp", "")
    nonce = request.headers.get("X-Gastro-Nonce", "")
    sig = request.headers.get("X-Gastro-Sig", "")
    requested_with = request.headers.get("X-Requested-With", "")

    if difficulty == Difficulty.MEDIUM:
        if is_bot_user_agent(ua):
            return FingerprintCheck(
                ok=False,
                reason="medium_bot_ua_on_api",
                client_fingerprint=fp_token or "bot",
                suspicious=True,
            )
        return FingerprintCheck(
            ok=True,
            reason="medium_ok",
            client_fingerprint=fp_token or "medium-client",
            suspicious=not fp_token,
        )

    # Hard mode: require browser-like UA, XHR header, fingerprint, nonce, and valid signature.
    if is_bot_user_agent(ua):
        return FingerprintCheck(
            ok=False,
            reason="blocked_user_agent",
            client_fingerprint=fp_token or "bot",
            suspicious=True,
        )

    if requested_with.lower() != "xmlhttprequest":
        return FingerprintCheck(
            ok=False,
            reason="missing_xhr_header",
            client_fingerprint=fp_token or "missing-xhr",
            suspicious=True,
        )

    if len(fp_token) < 12:
        return FingerprintCheck(
            ok=False,
            reason="missing_fingerprint",
            client_fingerprint="missing",
            suspicious=True,
        )

    if not nonce or len(nonce) < 6:
        return FingerprintCheck(
            ok=False,
            reason="missing_nonce",
            client_fingerprint=fp_token,
            suspicious=True,
        )

    expected = compute_api_signature(fp_token, nonce, city_slug)
    if sig != expected:
        return FingerprintCheck(
            ok=False,
            reason="invalid_signature",
            client_fingerprint=fp_token,
            suspicious=True,
        )

    return FingerprintCheck(
        ok=True,
        reason="hard_verified",
        client_fingerprint=fp_token,
        suspicious=False,
    )
