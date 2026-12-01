# GastroRadar — Local Web Scraping & Data Cleaning Sandbox

A local Flask MVVM restaurant directory built for students to practice web scraping, network inspection, browser fingerprinting analysis, and data cleaning.

## Quick Start

1. **Install dependencies** (inside your virtual environment):
   ```bash
   pip install -r requirements.txt
   ```

2. **Build the encrypted SQLite database** from `economicref-france-sirene-v3.csv` (one-time step):
   ```bash
   python scripts/build_db.py
   ```

3. **Run the local server** (`127.0.0.1:5000`):
   ```bash
   # Default mode: hard
   python run.py

   # Medium mode
   DIFFICULTY=medium python run.py
   ```

## Difficulty Modes (`DIFFICULTY`)

| Feature / Trap | `medium` | `hard` *(default)* |
|---|---|---|
| `robots.txt` (`Disallow: /`) | Active | Active |
| Non-semantic HTML (`div`/`ul`/`li`) | Active | Active |
| Non-restaurant decoy in last position of every page | Active | Active |
| Noisy names, addresses & phone numbers | Active | Active + zero-width chars + CSS-hidden decoy digits |
| Anti-AI prompt injection traps in DOM | Active | Active |
| Rate limiting (`<=10/min` ok, `>10` progressive `x1.05`, `>100` HTTP `429`) | Mild delay | Strict delay (up to 20s) + `429` |
| Pagination trap (`-1` every 10 visits, `-20` every 20 visits, hidden decoy link) | Disabled | Active |
| User-Agent, custom headers & local FingerprintJS verification | Tolerant | Strict (`403` on bots / invalid signature) |
| Undocumented internal API (`/api/_v0/x/pulse/<city>`) | Plain JSON | XOR + Base64 reversed payload + signed headers |

## Architecture (MVVM)

- **Models** (`src/gastro_radar/models/`): Read-only SQLite access and Fernet decryption over cryptic tables (`t_9x7k_q2`, `t_4m1z_v8`, `t_0b8w_n3`).
- **ViewModels** (`src/gastro_radar/viewmodels/`): Shapes city/home data, injects data noise, phone obfuscation, last-position non-restaurant decoys, AI traps, and obfuscated API payloads.
- **Views** (`src/gastro_radar/views/`, `templates/`, `static/`): Flask blueprints, Jinja2 templates, offline TripAdvisor-style CSS, local FingerprintJS-style script (`fp_collect.js`), and async JS loader (`loader.js`).
- **Security** (`src/gastro_radar/security/`): Sliding-window rate limiter, User-Agent/header/fingerprint validator, and stateful pagination trap.

## Running Tests

```bash
pytest -v
```
