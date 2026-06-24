"""Microsoft Graph authentication via MSAL.

Uses the OAuth 2.0 client credentials flow: the Entra ID app
authenticates itself with its client secret (no user signed in) and
acquires an access token scoped to ``https://graph.microsoft.com``.

The same ``GraphTokenProvider`` will be reused in later phases to call
SharePoint, Outlook, and Teams APIs.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

import msal

logger = logging.getLogger(__name__)

_AUTHORITY_FMT = "https://login.microsoftonline.com/{tenant_id}"
_DEFAULT_SCOPE = ["https://graph.microsoft.com/.default"]


@dataclass(frozen=True)
class GraphCredentials:
    """The three values from your Entra ID app registration."""

    tenant_id: str
    client_id: str
    client_secret: str


class GraphTokenProvider:
    """Caches and renews Microsoft Graph access tokens via MSAL."""

    def __init__(self, credentials: GraphCredentials):
        self._credentials = credentials
        self._app = msal.ConfidentialClientApplication(
            client_id=credentials.client_id,
            client_credential=credentials.client_secret,
            authority=_AUTHORITY_FMT.format(tenant_id=credentials.tenant_id),
        )

    def get_token(self) -> str:
        """Return a valid Graph access token.

        MSAL caches the token in-memory and refreshes it automatically
        on subsequent calls when it's still valid.
        """
        result = self._app.acquire_token_for_client(scopes=_DEFAULT_SCOPE)
        if "access_token" not in result:
            raise RuntimeError(
                "Failed to acquire Graph token: "
                f"{result.get('error')}: {result.get('error_description')}"
            )
        logger.debug("Acquired Graph access token")
        return result["access_token"]
