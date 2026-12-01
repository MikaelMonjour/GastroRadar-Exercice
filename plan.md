# Implementation Plan — GastroRadar (Local Scraping Sandbox)

## Objective

Build a local Flask MVVM restaurant directory web application (`127.0.0.1:5000`) backed by an encrypted SQLite database populated from `economicref-france-sirene-v3.csv` (411,028 rows) plus deterministic `Faker` data. The app trains students to inspect network traffic, bypass anti-scraping traps, and clean messy data to produce a clean city-level CSV.

## Difficulty Modes

Configured via `DIFFICULTY` environment variable (`hard` by default; `medium` optional):

- **medium**: blocking `robots.txt`, non-semantic HTML, noisy fields, non-restaurant trap in last position of every page, anti-AI prompt injection traps, mild progressive rate limiting, plain JSON JS hydration.
- **hard** *(default)*: all `medium` traps plus deceptive pagination (`-1` every 10 visits, `-20` every 20 visits, decoy links), strict User-Agent / custom header / local FingerprintJS verification, hidden undocumented internal API with Base64 + XOR/obfuscated payloads, zero-width & CSS-hidden phone decoys, strict rate limiting (`<=10/min` ok, `>10/min` `x1.05` progressive tarpit capped at 20s, `>100/min` HTTP `429`).

## Milestones

| # | Milestone | Deliverable | Verification Criterion |
|---|---|---|---|
| **J1** | Encrypted SQLite ETL | `scripts/build_db.py`, `src/gastro_radar/crypto.py` | 100% of Sirene CSV rows + Faker fields + non-restaurant decoys stored in cryptic-named encrypted SQLite tables with indexed city HMAC lookup |
| **J2** | Flask MVVM Core & UI | `models/`, `viewmodels/`, `views/pages.py`, `templates/`, `static/style.css` | App runs offline on `127.0.0.1:5000`, renders TripAdvisor-style home, top French cities directory, and paginated city restaurant lists |
| **J3** | Anti-Scraping & Content Traps | `security/`, `views/internal_api.py`, `static/fp_collect.js`, `static/loader.js` | All traps toggle cleanly via `DIFFICULTY=medium\|hard`; rate limit, 429, pagination trap, FingerprintJS, headers, Base64 API, last-item non-restaurant, phone obfuscation, AI traps, and `robots.txt` verified |
| **J4** | End-to-End Verification & Docs | `tests/`, `README.md`, `run.py` | Automated test suite passes; naive scraper fails while a clean scraper extracts accurate city data; teacher run instructions documented |
