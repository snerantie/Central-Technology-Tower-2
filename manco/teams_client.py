"""Microsoft Teams client built on the Workflows webhook trigger.

We use the modern Power Automate "Post to a channel when a webhook request
is received" trigger, which replaces the deprecated Office 365 Connector
Incoming Webhooks. The payload is an Adaptive Card wrapped in a Teams
attachment envelope.

This client is deliberately minimal — it only knows how to POST a card.
Future phases will add interactive actions for ticket approvals.
"""
from __future__ import annotations

import logging
from typing import Any, Optional

import requests

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT_SECONDS = 30
ADAPTIVE_CARD_VERSION = "1.4"


class TeamsClient:
    """Posts Adaptive Cards to a Teams channel via a Workflow webhook."""

    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url

    def post_text(self, message: str, title: Optional[str] = None) -> None:
        """Convenience wrapper for posting a simple text message."""
        body: list[dict[str, Any]] = []
        if title:
            body.append(
                {
                    "type": "TextBlock",
                    "text": title,
                    "weight": "Bolder",
                    "size": "Medium",
                    "wrap": True,
                }
            )
        body.append({"type": "TextBlock", "text": message, "wrap": True})
        self.post_card(body)

    def post_card(
        self,
        body: list[dict[str, Any]],
        actions: Optional[list[dict[str, Any]]] = None,
    ) -> None:
        """Post an Adaptive Card with the given body and optional actions."""
        card: dict[str, Any] = {
            "type": "AdaptiveCard",
            "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
            "version": ADAPTIVE_CARD_VERSION,
            "body": body,
        }
        if actions:
            card["actions"] = actions

        payload = {
            "type": "message",
            "attachments": [
                {
                    "contentType": "application/vnd.microsoft.card.adaptive",
                    "content": card,
                }
            ],
        }
        logger.debug("Posting Adaptive Card to Teams webhook")
        response = requests.post(
            self.webhook_url, json=payload, timeout=DEFAULT_TIMEOUT_SECONDS
        )
        response.raise_for_status()
