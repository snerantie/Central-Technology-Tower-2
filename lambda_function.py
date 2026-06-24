"""AWS Lambda entry point.

Currently routes everything to the Phase 0 smoke test handler. As more
phases are added, this dispatcher can branch on ``event["task"]`` (or an
EventBridge rule name) to pick the right handler.
"""
from __future__ import annotations

import json
import logging
from typing import Any

from manco.handlers.phase0_smoke_test import run as run_smoke_test

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """Lambda handler. ``event`` and ``context`` follow the AWS Lambda contract."""
    logger.info("Lambda invoked with event keys: %s", list((event or {}).keys()))
    try:
        result = run_smoke_test()
        return {
            "statusCode": 200,
            "body": json.dumps(result),
        }
    except Exception as exc:  # noqa: BLE001 — we want a clean error envelope
        logger.exception("Smoke test failed")
        return {
            "statusCode": 500,
            "body": json.dumps({"error": str(exc), "type": type(exc).__name__}),
        }
