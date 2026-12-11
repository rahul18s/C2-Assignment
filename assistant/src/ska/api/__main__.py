"""Run HTTP API: python -m ska.api [--host 0.0.0.0 --port 6565]."""

from __future__ import annotations

import argparse

from ska.config import DEFAULT_API_PORT


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Secure Knowledge Assistant HTTP API")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=DEFAULT_API_PORT)
    args = parser.parse_args(argv)

    import uvicorn

    from ska.api.app import create_default_app

    uvicorn.run(create_default_app(), host=args.host, port=args.port, factory=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())