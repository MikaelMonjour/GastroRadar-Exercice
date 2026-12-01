"""Local entrypoint for running GastroRadar on 127.0.0.1."""

from __future__ import annotations

import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from gastro_radar import create_app  # noqa: E402
from gastro_radar.config import AppConfig  # noqa: E402


def main() -> None:
    config = AppConfig.from_env()
    if not config.db_path.exists():
        print(
            f"[ERROR] Encrypted database not found at {config.db_path}.\n"
            "Run: python scripts/build_db.py",
            file=sys.stderr,
        )
        sys.exit(1)

    app = create_app(config)
    print(
        f"GastroRadar running on http://{config.host}:{config.port} "
        f"[DIFFICULTY={config.difficulty.value}]"
    )
    app.run(host=config.host, port=config.port, debug=False, threaded=True)


if __name__ == "__main__":
    main()
