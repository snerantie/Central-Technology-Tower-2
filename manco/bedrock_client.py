"""AWS Bedrock client wrapper using the Converse API.

The Converse API is the unified interface across Bedrock-hosted models, and
it is the recommended way to call Amazon Nova models (Lite/Micro/Pro). It
abstracts away the per-model JSON schema differences.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import boto3

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class BedrockResponse:
    """Result of a single ``converse`` call."""

    text: str
    input_tokens: int
    output_tokens: int


class BedrockClient:
    """Minimal wrapper around bedrock-runtime ``converse``."""

    def __init__(self, region: str, model_id: str):
        self.region = region
        self.model_id = model_id
        self._client = boto3.client("bedrock-runtime", region_name=region)

    def generate(
        self,
        prompt: str,
        system: str = "",
        max_tokens: int = 1024,
        temperature: float = 0.3,
    ) -> BedrockResponse:
        """Send a single user-turn prompt and return the model's text response."""
        kwargs: dict[str, Any] = {
            "modelId": self.model_id,
            "messages": [
                {"role": "user", "content": [{"text": prompt}]},
            ],
            "inferenceConfig": {
                "maxTokens": max_tokens,
                "temperature": temperature,
            },
        }
        if system:
            kwargs["system"] = [{"text": system}]

        logger.debug(
            "Calling Bedrock model=%s region=%s prompt_chars=%d",
            self.model_id,
            self.region,
            len(prompt),
        )
        response = self._client.converse(**kwargs)

        usage = response.get("usage") or {}
        message = response["output"]["message"]
        # ``content`` is a list of blocks; for text-only responses there is
        # exactly one block of type "text".
        text_parts = [
            block["text"] for block in message.get("content", []) if "text" in block
        ]
        text = "\n".join(text_parts).strip()

        return BedrockResponse(
            text=text,
            input_tokens=int(usage.get("inputTokens", 0)),
            output_tokens=int(usage.get("outputTokens", 0)),
        )
