"""End-to-end test: naive scraper fails while a clean scraper extracts accurate city data."""

from __future__ import annotations

import base64
import json
import re

from gastro_radar.crypto import deobfuscate_payload
from gastro_radar.security.fingerprint import compute_api_signature

BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "fr-FR,fr;q=0.9",
}


def test_clean_scraper_extracts_all_paris_restaurants_and_filters_decoy(hard_app) -> None:
    """Simulate a student scraper bypassing HARD traps and cleaning decoys/phones."""
    client = hard_app.test_client()

    # 1. Naive scraper gets blocked immediately.
    naive = client.get("/ville/paris", headers={"User-Agent": "python-requests/2.31"})
    assert naive.status_code == 403

    # 2. Clean scraper fetches HTML with browser UA + extracts data-ctx.
    fp = "cleanfp0123456789abcdef"
    html_resp = client.get(
        "/ville/paris?page=1",
        headers={**BROWSER_HEADERS, "X-Gastro-Fp": fp},
    )
    assert html_resp.status_code == 200
    html = html_resp.get_data(as_text=True)

    # Verify AI trap and CSS phone decoy class are present in HARD HTML.
    assert 'class="a-i0"' in html
    assert 'class="v-k9"' in html

    # Extract SSR SIRETs
    ssr_sirets = re.findall(r"SIRET:\s*(\d{14})", html)
    assert len(ssr_sirets) == 8

    # Extract loader context and call undocumented API with valid signature.
    ctx_match = re.search(r'data-ctx="([^"]+)"', html)
    assert ctx_match is not None
    ctx = json.loads(base64.b64decode(ctx_match.group(1)).decode("utf-8"))

    nonce = "studentnonce42"
    sig = compute_api_signature(fp, nonce, ctx["s"])
    api_resp = client.get(
        f"/api/_v0/x/pulse/{ctx['s']}?p={ctx['p']}&e={ctx['e']}",
        headers={
            **BROWSER_HEADERS,
            "X-Requested-With": "XMLHttpRequest",
            "X-Gastro-Fp": fp,
            "X-Gastro-Nonce": nonce,
            "X-Gastro-Sig": sig,
        },
    )
    assert api_resp.status_code == 200
    payload = api_resp.get_json()
    envelope = deobfuscate_payload(payload["blob"], nonce)
    js_items = envelope["items"]

    # Last item on page is a non-restaurant decoy -> filter NAF starting with "56."
    assert not js_items[-1]["naf"].startswith("56.")
    real_js_items = [item for item in js_items if item["naf"].startswith("56.")]

    # Clean phone by ignoring hidden decoy spans (h=True) and stripping non-digits.
    for item in real_js_items:
        visible_phone = "".join(p["t"] for p in item["tel_parts"] if not p["h"])
        digits = "".join(ch for ch in visible_phone if ch.isdigit())
        assert len(digits) == 10

    all_paris_sirets = set(ssr_sirets) | {item["siret"] for item in real_js_items}
    assert len(all_paris_sirets) == 10
