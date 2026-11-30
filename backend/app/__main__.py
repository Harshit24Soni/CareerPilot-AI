"""Entrypoint for `python -m app` ensuring Windows SelectorEventLoop compatibility for psycopg."""

from __future__ import annotations

import argparse
import sys

import uvicorn


def main() -> None:
    """Run Uvicorn with SelectorEventLoop on Windows for psycopg v3 async support."""
    parser = argparse.ArgumentParser(description="Run CareerPilot AI FastAPI server.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--reload", action="store_true")
    args = parser.parse_args()

    loop_mode = "asyncio:SelectorEventLoop" if sys.platform == "win32" else "auto"
    uvicorn.run(
        "app.main:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        loop=loop_mode,
    )


if __name__ == "__main__":
    main()
