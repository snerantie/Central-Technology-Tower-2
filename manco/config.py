"""Centralised configuration loaded from environment variables."""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional

# python-dotenv is optional in Lambda (env vars come from the platform),
# but useful when running locally.
try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass


class ConfigError(RuntimeError):
    """Raised when required configuration is missing or malformed."""


@dataclass(frozen=True)
class Config:
    """Strongly-typed view of the environment-driven configuration."""

    # --- Jira ---
    jira_base_url: str
    jira_email: str
    jira_api_token: str

    # --- Microsoft Graph (Entra ID app) ---
    graph_tenant_id: str
    graph_client_id: str
    graph_client_secret: str

    # --- Email delivery ---
    email_from: str
    email_to: tuple[str, ...]

    # --- AWS Bedrock ---
    aws_region: str
    bedrock_model_id: str

    # --- Phase 0 smoke test ---
    smoke_test_issue_key: Optional[str]

    @classmethod
    def from_env(cls) -> "Config":
        """Build a Config from process environment variables.

        Raises:
            ConfigError: if any required variable is missing.
        """

        def required(key: str) -> str:
            value = os.environ.get(key, "").strip()
            if not value:
                raise ConfigError(f"Missing required environment variable: {key}")
            return value

        email_to_raw = required("EMAIL_TO")
        email_to = tuple(
            addr.strip() for addr in email_to_raw.split(",") if addr.strip()
        )
        if not email_to:
            raise ConfigError("EMAIL_TO must contain at least one address.")

        return cls(
            jira_base_url=required("JIRA_BASE_URL").rstrip("/"),
            jira_email=required("JIRA_EMAIL"),
            jira_api_token=required("JIRA_API_TOKEN"),
            graph_tenant_id=required("GRAPH_TENANT_ID"),
            graph_client_id=required("GRAPH_CLIENT_ID"),
            graph_client_secret=required("GRAPH_CLIENT_SECRET"),
            email_from=required("EMAIL_FROM"),
            email_to=email_to,
            aws_region=os.environ.get("AWS_REGION", "us-east-1").strip(),
            bedrock_model_id=os.environ.get(
                "BEDROCK_MODEL_ID", "us.amazon.nova-lite-v1:0"
            ).strip(),
            smoke_test_issue_key=(
                os.environ.get("SMOKE_TEST_ISSUE_KEY", "").strip() or None
            ),
        )
