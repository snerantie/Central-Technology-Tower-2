"""Run the Phase 0 smoke test from your local machine.

Usage:
    python -m scripts.run_smoke_test

Reads configuration from a .env file (or process environment) and posts
the result Adaptive Card to your Teams channel.
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

# Make the project root importable when the script is run directly.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from manco.handlers.phase0_smoke_test import run  # noqa: E402


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    result = run()
    print("\nSmoke test complete:")
    for key, value in result.items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
