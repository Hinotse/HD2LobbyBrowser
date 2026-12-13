"""Orbit HD2 desktop entry point."""

import sys

from overlay.discovery import scan, send

if __name__ == "__main__":
    if sys.argv[1:2] == ["--scan"]:
        try:
            result = scan(int(sys.argv[2]) if len(sys.argv) == 3 else None)
        except Exception as exc:  # noqa: BLE001 - turn worker failures into an actionable UI state
            result = {"error": "search", "detail": str(exc)}
        send(result)
    else:
        from overlay.window import run

        sys.exit(run())
