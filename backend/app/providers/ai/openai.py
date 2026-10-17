"""OpenAI REST adapter. No SDK retries, fallback or stored completions."""

from typing import Any

import httpx

from app.config import Settings
from app.providers.ai.base import OUTPUT_SCHEMA, DraftRequest, ProviderError, RawDrafts
from app.providers.ai.prompt import SYSTEM_PROMPT, user_data


class OpenAIProvider:
    def __init__(self, config: Settings) -> None:
        self.config = config

    async def complete(
        self, system: str, data: str, schema: dict[str, Any], *, timeout: float
    ) -> RawDrafts:
        try:
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
                response = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={
                        "Authorization": "Bearer " + self.config.openai_api_key.get_secret_value()
                    },
                    json={
                        "model": self.config.ai_model,
                        "messages": [
                            {"role": "system", "content": system},
                            {"role": "user", "content": data},
                        ],
                        "response_format": {
                            "type": "json_schema",
                            "json_schema": {
                                "name": "strivx_output",
                                "strict": True,
                                "schema": schema,
                            },
                        },
                        "max_completion_tokens": self.config.ai_max_tokens,
                        "store": False,
                    },
                )
        except httpx.TimeoutException:
            # An ambiguous timeout may already be billable: do not retry automatically.
            raise ProviderError("provider_timeout") from None
        except httpx.RequestError:
            raise ProviderError("provider_connection") from None
        if response.status_code != 200:
            code = (
                "provider_credentials"
                if response.status_code in {401, 403}
                else "provider_rate_limited"
                if response.status_code == 429
                else "provider_failed"
            )
            try:
                delay = min(30.0, max(0.0, float(response.headers.get("retry-after", "0"))))
            except ValueError:
                delay = 0.0
            # Only explicit rate rejection is safely retryable, not ambiguous 5xx.
            raise ProviderError(code, transient=response.status_code == 429, retry_after=delay)
        try:
            result = response.json()
            choice = result["choices"][0]
            content = choice["message"]["content"]
            if (
                choice["finish_reason"] != "stop"
                or choice["message"].get("refusal")
                or not isinstance(content, str)
                or not content
            ):
                raise ValueError
            usage = result.get("usage") or {}

            def count(key: str) -> int | None:
                value = usage.get(key)
                return value if type(value) is int and value >= 0 else None

            return RawDrafts(content, count("prompt_tokens"), count("completion_tokens"))
        except (ValueError, KeyError, IndexError, TypeError):
            raise ProviderError("invalid_output") from None

    async def generate(self, request: DraftRequest, *, timeout: float) -> RawDrafts:
        return await self.complete(
            SYSTEM_PROMPT, user_data(request), OUTPUT_SCHEMA, timeout=timeout
        )
