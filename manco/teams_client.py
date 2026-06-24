"""Microsoft Teams client built on Power Automate webhook triggers.

We support two payload shapes for Power Automate's "When a Teams webhook
request is received" trigger:

1. ``post_message`` (used by Phase 0) sends a flat JSON object:
   ``{"title": "...", "message_html": "..."}``. The companion flow uses
   "Post message in a chat or channel" with the title and HTML message
   plugged in. This is the easiest flow to configure in Power Automate.

2. ``post_card`` sends a full Teams attachment envelope wrapping an
   Adaptive Card. This is what we will switch to in Phase 3 when we need
   interactive Approve / Edit / Reject buttons on proposed tickets.
"""
from __future__ import annotations

import logging
from typing import Any, Optional

import requests

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT_SECONDS = 30
ADAPTIVE_CARD_VERSION = "1.4"


class TeamsClient:
    """Posts messages to a Teams channel via a Power Automate webhook."""

    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url

    def post_message(self, title: str, message_html: str) -> None:
        """Send a simple ``{title, message_html}`` payload.

        Pairs with a Power Automate flow that uses the "Post message in
        a chat or channel" action and renders ``message_html`` directly.
        """
        payload = {"title": title, "message_html": message_html}
        logger.debug("Posting plain message to Teams webhook")
        response = requests.post(
            self.webhook_url, json=payload, timeout=DEFAULT_TIMEOUT_SECONDS
        )
        response.raise_for_status()

    def post_text(self, message: str, title: Optional[str] = None) -> None:
        """Convenience wrapper for posting a simple text message as an
        Adaptive Card. Kept for compatibility with future phases."""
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
        """Post an Adaptive Card with the given body and optional actions.

        Used in later phases for interactive cards (e.g. Approve / Reject
        ticket buttons). The companion Power Automate flow needs the
        "Post adaptive card in a chat or channel" action.
        """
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
