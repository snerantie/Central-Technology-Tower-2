"""Microsoft Graph email client.

Sends mail via ``POST /users/{from-mailbox}/sendMail`` using the
``Mail.Send`` application permission. The Entra ID app must have that
permission granted with admin consent.
"""
from __future__ import annotations

import logging
from typing import Sequence

import requests

from manco.auth import GraphTokenProvider

logger = logging.getLogger(__name__)

_GRAPH_BASE = "https://graph.microsoft.com/v1.0"
_DEFAULT_TIMEOUT_SECONDS = 30


class GraphEmailClient:
    """Posts HTML email via Microsoft Graph as the configured mailbox."""

    def __init__(self, token_provider: GraphTokenProvider, from_address: str):
        self._token_provider = token_provider
        self._from_address = from_address

    def send_html(
        self,
        to: Sequence[str],
        subject: str,
        html_body: str,
        save_to_sent_items: bool = True,
    ) -> None:
        """Send an HTML email to one or more recipients.

        Args:
            to: list of recipient email addresses
            subject: email subject line
            html_body: HTML content of the email body
            save_to_sent_items: whether the sender's Sent Items folder
                should retain a copy (default True)
        """
        if not to:
            raise ValueError("At least one recipient address is required.")

        token = self._token_provider.get_token()
        url = f"{_GRAPH_BASE}/users/{self._from_address}/sendMail"
        payload = {
            "message": {
                "subject": subject,
                "body": {
                    "contentType": "HTML",
                    "content": html_body,
                },
                "toRecipients": [
                    {"emailAddress": {"address": addr}} for addr in to
                ],
            },
            "saveToSentItems": save_to_sent_items,
        }
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }
        logger.info(
            "Sending email from %s to %d recipient(s)",
            self._from_address,
            len(to),
        )
        response = requests.post(
            url,
            json=payload,
            headers=headers,
            timeout=_DEFAULT_TIMEOUT_SECONDS,
        )
        if response.status_code >= 400:
            # Surface Graph's error body for easier debugging.
            logger.error("Graph sendMail failed: %s %s", response.status_code, response.text)
            response.raise_for_status()
