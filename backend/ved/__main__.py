"""Entry point: ``python -m ved``. Normally started by the Electron main process."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import uvicorn
from dotenv import load_dotenv

from .config import HOST, ConfigError, Settings
from .server import create_app


def main() -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    # Developer keys only: <repo>/.env (git-ignored). Users' keys live in the OS keychain.
    load_dotenv(Path(__file__).resolve().parents[2] / ".env")
    try:
        settings = Settings.from_env()
    except ConfigError as e:
        print(f"ved-backend: {e}", file=sys.stderr)
        sys.exit(2)

    # access_log off: never log request details (spec section 13: no chat content in logs).
    uvicorn.run(create_app(settings), host=HOST, port=settings.port, access_log=False)


if __name__ == "__main__":
    main()
