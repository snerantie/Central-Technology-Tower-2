"""Thin Jira Cloud REST API client.

Only the bits we need for Phase 0 are implemented. Future phases will add
search (JQL), comments, transitions, and create-issue support.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Optional

import requests
from requests.auth import HTTPBasicAuth

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT_SECONDS = 30


@dataclass(frozen=True)
class JiraIssue:
    """A small projection of a Jira issue, optimised for prompting."""

    key: str
    summary: str
    status: str
    description: Optional[str]
    assignee: Optional[str]
    url: str


class JiraClient:
    """Wraps the Atlassian REST API v3 with API-token basic auth."""

    def __init__(self, base_url: str, email: str, api_token: str):
        self.base_url = base_url.rstrip("/")
        self._auth = HTTPBasicAuth(email, api_token)
        self._headers = {"Accept": "application/json"}

    def get_issue(self, issue_key: str) -> JiraIssue:
        """Fetch a single issue by its key (e.g. ``PROJ-123``)."""
        url = f"{self.base_url}/rest/api/3/issue/{issue_key}"
        logger.debug("GET %s", url)
        response = requests.get(
            url,
            auth=self._auth,
            headers=self._headers,
            timeout=DEFAULT_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        data = response.json()
        fields = data.get("fields", {}) or {}

        return JiraIssue(
            key=data["key"],
            summary=fields.get("summary", "") or "",
            status=((fields.get("status") or {}).get("name")) or "Unknown",
            description=_flatten_adf(fields.get("description")),
            assignee=(fields.get("assignee") or {}).get("displayName"),
            url=f"{self.base_url}/browse/{data['key']}",
        )


def _flatten_adf(node: Any) -> Optional[str]:
    """Flatten Atlassian Document Format into plain text.

    Jira Cloud returns descriptions in ADF (a JSON tree). For prompting we
    only need the text content; we walk the tree and collect ``text`` nodes,
    inserting newlines between block-level elements.
    """
    if not node:
        return None

    parts: list[str] = []

    def walk(n: Any) -> None:
        if isinstance(n, dict):
            if n.get("type") == "text":
                parts.append(n.get("text", ""))
            for child in n.get("content", []) or []:
                walk(child)
            if n.get("type") in {"paragraph", "heading", "bulletList", "orderedList"}:
                parts.append("\n")
        elif isinstance(n, list):
            for child in n:
                walk(child)

    walk(node)
    text = "".join(parts).strip()
    return text or None
