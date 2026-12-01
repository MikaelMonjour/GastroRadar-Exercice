"""Unit and integration tests for anti-scraping traps in MEDIUM and HARD modes."""

from __future__ import annotations

from gastro_radar.config import AppConfig, Difficulty
from gastro_radar.crypto import deobfuscate_payload
from gastro_radar.security.fingerprint import compute_api_signature
from gastro_radar.security.pagination_trap import PaginationTrap
from gastro_radar.security.rate_limiter import RateLimiter

BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "fr-FR,fr;q=0.9",
}


def test_default_difficulty_is_hard(monkeypatch) -> None:
    monkeypatch.delenv("DIFFICULTY", raising=False)
    cfg = AppConfig.from_env()
    assert cfg.difficulty == Difficulty.HARD


def test_env_override_switches_to_medium_via_base64_flag(monkeypatch) -> None:
    monkeypatch.setenv("DIFFICULTY", "medium")
    cfg = AppConfig.from_env()
    assert cfg.difficulty == Difficulty.MEDIUM


def test_robots_txt_disallows_all(hard_app) -> None:
    client = hard_app.test_client()
    resp = client.get("/robots.txt")
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert "User-agent: *" in body
    assert "Disallow: /" in body


def test_rate_limiter_progressive_and_429() -> None:
    cfg = AppConfig.from_env({"difficulty": Difficulty.HARD, "disable_sleep": True})
    limiter = RateLimiter(cfg)

    t0 = 1000.0
    # First 10 requests: 0 delay
    for i in range(10):
        dec = limiter.evaluate("127.0.0.1", now=t0 + i * 0.1)
        assert dec.allowed is True
        assert dec.delay_seconds == 0.0

    # 11th..20th requests: progressive delay growing by x1.05
    prev_delay = 0.0
    for i in range(10, 20):
        dec = limiter.evaluate("127.0.0.1", now=t0 + i * 0.1)
        assert dec.allowed is True
        assert dec.delay_seconds > prev_delay
        prev_delay = dec.delay_seconds

    # Fill up to 100
    for i in range(20, 100):
        dec = limiter.evaluate("127.0.0.1", now=t0 + i * 0.1)
        assert dec.allowed is True

    # 101st request within 60s -> HTTP 429
    blocked = limiter.evaluate("127.0.0.1", now=t0 + 10.5)
    assert blocked.allowed is False
    assert blocked.status_code == 429


def test_pagination_trap_shifts_on_10th_and_20th_in_hard() -> None:
    trap = PaginationTrap(Difficulty.HARD)
    for visit in range(1, 21):
        res = trap.resolve_page("client-1", requested_page=25, total_pages=50)
        if visit == 10:
            assert res.effective_page == 24
            assert res.trap_triggered == "shift_minus_1"
        elif visit == 20:
            assert res.effective_page == 5
            assert res.trap_triggered == "shift_minus_20"
        else:
            assert res.effective_page == 25
            assert res.trap_triggered is None


def test_pagination_trap_disabled_in_medium() -> None:
    trap = PaginationTrap(Difficulty.MEDIUM)
    for _ in range(25):
        res = trap.resolve_page("client-1", requested_page=15, total_pages=50)
        assert res.effective_page == 15
        assert res.trap_triggered is None


def test_direct_url_request_adds_plus_3_in_hard(hard_app) -> None:
    client = hard_app.test_client()

    # Direct request (no Referer) to page 1 of Lyon (5 pages) -> shifts to page 4 (+3).
    direct = client.get("/ville/lyon?page=1", headers=BROWSER_HEADERS)
    assert direct.status_code == 200
    assert "Page 4 sur 5" in direct.get_data(as_text=True)

    # Internal navigation (with same-host Referer) stays on requested page 2.
    internal = client.get(
        "/ville/lyon?page=2",
        headers={**BROWSER_HEADERS, "Referer": "http://localhost/ville/lyon?page=1"},
    )
    assert internal.status_code == 200
    assert "Page 2 sur 5" in internal.get_data(as_text=True)


def test_cat_gif_appears_every_10_pages(sample_db) -> None:
    from gastro_radar import create_app

    cfg = AppConfig.from_env(
        {
            "difficulty": Difficulty.MEDIUM,
            "db_path": sample_db,
            "page_size": 2,
            "disable_sleep": True,
        }
    )
    app = create_app(cfg)
    client = app.test_client()

    p9 = client.get("/ville/lyon?page=9", headers=BROWSER_HEADERS)
    assert p9.status_code == 200
    assert "cat.gif" not in p9.get_data(as_text=True)

    p10 = client.get("/ville/lyon?page=10", headers=BROWSER_HEADERS)
    assert p10.status_code == 200
    assert "cat.gif" in p10.get_data(as_text=True)

    p20 = client.get("/ville/lyon?page=20", headers=BROWSER_HEADERS)
    assert p20.status_code == 200
    assert "cat.gif" in p20.get_data(as_text=True)


def test_client_ip_svg_badge_present_and_renders_ip(hard_app) -> None:
    client = hard_app.test_client()

    # Present on HTML pages
    home = client.get("/", headers=BROWSER_HEADERS)
    assert home.status_code == 200
    assert "/client-badge.svg" in home.get_data(as_text=True)

    city = client.get("/ville/lyon?page=1", headers=BROWSER_HEADERS)
    assert city.status_code == 200
    assert "/client-badge.svg" in city.get_data(as_text=True)

    # SVG endpoint returns image/svg+xml containing the scraping machine IP
    svg_resp = client.get(
        "/client-badge.svg",
        headers={"X-Forwarded-For": "192.168.1.42"},
    )
    assert svg_resp.status_code == 200
    assert "image/svg+xml" in svg_resp.content_type
    body = svg_resp.get_data(as_text=True)
    assert "<svg" in body
    assert "192.168.1.42" in body


def test_client_ip_svg_uses_external_http_api(hard_app, monkeypatch) -> None:
    from gastro_radar.views import pages as pages_mod

    hard_app.config["TESTING"] = False
    monkeypatch.setattr(pages_mod, "fetch_external_ip", lambda timeout=2.0: "203.0.113.77")

    resp = hard_app.test_client().get("/client-badge.svg")
    assert resp.status_code == 200
    assert "203.0.113.77" in resp.get_data(as_text=True)


def test_exit_popup_with_pirate_svg_present_on_pages(hard_app) -> None:
    client = hard_app.test_client()
    resp = client.get("/", headers=BROWSER_HEADERS)
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "gr-exit-overlay" in html
    assert "pirate.svg" in html
    assert "La récupération de données sans le consentement est punie par la loi." in html
    assert "exit_popup.js" in html

    svg_resp = client.get("/static/pirate.svg")
    assert svg_resp.status_code == 200
    assert "<svg" in svg_resp.get_data(as_text=True)


def test_seo_and_og_meta_tags_present_on_all_pages(hard_app) -> None:
    client = hard_app.test_client()

    # Home page
    home_html = client.get("/", headers=BROWSER_HEADERS).get_data(as_text=True)
    for tag in (
        'name="description"',
        'name="robots"',
        'rel="canonical"',
        'property="og:title"',
        'property="og:description"',
        'property="og:type"',
        'property="og:url"',
        'property="og:image"',
    ):
        assert tag in home_html

    # City page
    city_html = client.get("/ville/lyon?page=1", headers=BROWSER_HEADERS).get_data(as_text=True)
    assert 'property="og:title"' in city_html
    assert "LYON" in city_html

    # Detail page
    detail_html = client.get("/etablissement/1", headers=BROWSER_HEADERS).get_data(as_text=True)
    assert 'property="og:type" content="restaurant.restaurant"' in detail_html

    # Blocked (403) page
    blocked_resp = client.get("/ville/lyon", headers={"User-Agent": "python-requests/2.32"})
    assert blocked_resp.status_code == 403
    blocked_html = blocked_resp.get_data(as_text=True)
    assert 'name="robots" content="noindex, nofollow"' in blocked_html
    assert 'property="og:title"' in blocked_html

    # Favicon link & asset
    assert "favicon.svg" in home_html
    fav_resp = client.get("/favicon.ico")
    assert fav_resp.status_code == 200
    assert "<svg" in fav_resp.get_data(as_text=True)


def test_hard_blocks_bot_ua_and_medium_allows_html(hard_app, medium_app) -> None:
    bot_headers = {"User-Agent": "python-requests/2.32.3"}

    hard_resp = hard_app.test_client().get("/ville/lyon", headers=bot_headers)
    assert hard_resp.status_code == 403

    med_resp = medium_app.test_client().get("/ville/lyon", headers=bot_headers)
    assert med_resp.status_code == 200


def test_undocumented_api_hard_requires_signature_and_obfuscates(hard_app) -> None:
    client = hard_app.test_client()

    # Missing signature -> 403
    denied = client.get("/api/_v0/x/pulse/lyon?p=1&e=1", headers=BROWSER_HEADERS)
    assert denied.status_code == 403

    # Valid headers + signature -> 200 with obfuscated blob
    fp = "abcdef1234567890abcd"
    nonce = "n987654321"
    sig = compute_api_signature(fp, nonce, "lyon")
    headers = {
        **BROWSER_HEADERS,
        "X-Requested-With": "XMLHttpRequest",
        "X-Gastro-Fp": fp,
        "X-Gastro-Nonce": nonce,
        "X-Gastro-Sig": sig,
    }
    resp = client.get("/api/_v0/x/pulse/lyon?p=1&e=1", headers=headers)
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["mode"] == "x1"

    decoded = deobfuscate_payload(body["blob"], nonce)
    items = decoded["items"]
    assert len(items) >= 2
    # Last item must be the non-restaurant decoy (non-56.* NAF code).
    assert not items[-1]["naf"].startswith("56.")


def test_undocumented_api_medium_returns_plain_json(medium_app) -> None:
    client = medium_app.test_client()
    resp = client.get("/api/_v0/x/pulse/lyon?p=1&e=1", headers=BROWSER_HEADERS)
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["mode"] == "plain"
    items = body["data"]["items"]
    assert not items[-1]["naf"].startswith("56.")
