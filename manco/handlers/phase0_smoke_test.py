"""Phase 0 vertical slice.

Proves the four legs of the architecture work together:

    1. Read a single issue from Jira Cloud.
    2. Ask Bedrock Nova Lite for a two-sentence executive summary.
    3. Render the result as an Adaptive Card.
    4. Post it to a Teams channel via a Workflow webhook.

When this runs cleanly, the foundation for every later phase is in place.
"""
from __future__ import annotations

import logging
from typing import Any

from manco.bedrock_client import BedrockClient
from manco.config import Config, ConfigError
from manco.jira_client import JiraClient, JiraIssue
from manco.teams_client import TeamsClient

logger = logging.getLogger(__name__)


SUMMARISE_SYSTEM_PROMPT = (
    "You are a concise assistant for a busy executive. "
    "Given a Jira issue, write a two-sentence plain-English summary "
    "that captures (a) what the work is and (b) its current state. "
    "Do not invent facts that are not present in the input. "
    "Return only the summary text, with no preamble."
)


def run() -> dict[str, Any]:
    """Execute the smoke test end-to-end and return a small result dict."""
    config = Config.from_env()
    if not config.smoke_test_issue_key:
        raise ConfigError(
            "SMOKE_TEST_ISSUE_KEY environment variable must be set for the smoke test."
        )

    issue = _read_issue(config)
    ai_text, input_tokens, output_tokens = _summarise(config, issue)
    _post_to_teams(config, issue, ai_text, input_tokens, output_tokens)

    return {
        "issue_key": issue.key,
        "ai_summary": ai_text,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
    }


def _read_issue(config: Config) -> JiraIssue:
    logger.info("Reading Jira issue %s", config.smoke_test_issue_key)
    jira = JiraClient(
        base_url=config.jira_base_url,
        email=config.jira_email,
        api_token=config.jira_api_token,
    )
    issue = jira.get_issue(config.smoke_test_issue_key)  # type: ignore[arg-type]
    logger.info("Loaded %s — %s", issue.key, issue.summary)
    return issue


def _summarise(config: Config, issue: JiraIssue) -> tuple[str, int, int]:
    logger.info("Calling Bedrock model %s", config.bedrock_model_id)
    bedrock = BedrockClient(region=config.aws_region, model_id=config.bedrock_model_id)

    prompt = (
        f"Issue key: {issue.key}\n"
        f"Status: {issue.status}\n"
        f"Assignee: {issue.assignee or 'Unassigned'}\n"
        f"Summary: {issue.summary}\n\n"
        f"Description:\n{issue.description or '(no description)'}\n"
    )
    response = bedrock.generate(
        prompt=prompt,
        system=SUMMARISE_SYSTEM_PROMPT,
        max_tokens=300,
    )
    logger.info(
        "Bedrock returned %d output tokens (input %d)",
        response.output_tokens,
        response.input_tokens,
    )
    return response.text, response.input_tokens, response.output_tokens


def _post_to_teams(
    config: Config,
    issue: JiraIssue,
    ai_text: str,
    input_tokens: int,
    output_tokens: int,
) -> None:
    logger.info("Posting Adaptive Card to Teams")
    teams = TeamsClient(webhook_url=config.teams_webhook_url)
    teams.post_card(
        body=[
            {
                "type": "TextBlock",
                "text": "Manco AI smoke test",
                "weight": "Bolder",
                "size": "Medium",
                "wrap": True,
            },
            {
                "type": "TextBlock",
                "text": f"**{issue.key}** — {issue.summary}",
                "wrap": True,
            },
            {
                "type": "FactSet",
                "facts": [
                    {"title": "Status:", "value": issue.status},
                    {
                        "title": "Assignee:",
                        "value": issue.assignee or "Unassigned",
                    },
                ],
            },
            {
                "type": "TextBlock",
                "text": "**AI summary**",
                "weight": "Bolder",
                "wrap": True,
                "spacing": "Medium",
            },
            {
                "type": "TextBlock",
                "text": ai_text,
                "wrap": True,
            },
            {
                "type": "TextBlock",
                "text": f"Tokens: {input_tokens} in / {output_tokens} out",
                "isSubtle": True,
                "size": "Small",
                "wrap": True,
                "spacing": "Medium",
            },
        ],
        actions=[
            {
                "type": "Action.OpenUrl",
                "title": "Open in Jira",
                "url": issue.url,
            }
        ],
    )
