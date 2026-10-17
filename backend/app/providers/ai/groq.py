from typing import Any

from groq import APIConnectionError, APIStatusError, APITimeoutError, AsyncGroq

from app.config import Settings
from app.providers.ai.base import OUTPUT_SCHEMA, DraftRequest, ProviderError, RawDrafts
from app.providers.ai.prompt import SYSTEM_PROMPT, user_data


class GroqProvider:
    def __init__(self, config: Settings) -> None:
        self.config = config
        self.client = AsyncGroq(
            api_key=config.groq_api_key.get_secret_value(),
            max_retries=0,
            timeout=config.ai_attempt_timeout_seconds,
        )

    async def generate(self, request: DraftRequest, *, timeout: float) -> RawDrafts:
        return await self.complete(
            SYSTEM_PROMPT, user_data(request), OUTPUT_SCHEMA, timeout=timeout
        )

    async def complete(
        self, system: str, data: str, schema: dict[str, Any], *, timeout: float
    ) -> RawDrafts:
        try:
            result = await self.client.chat.completions.create(
                model=self.config.ai_model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": data},
                ],
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": "review_drafts",
                        "strict": True,
                        "schema": schema,
                    },
                },
                temperature=self.config.ai_temperature,
                max_completion_tokens=self.config.ai_max_tokens,
                reasoning_effort="low",
                timeout=timeout,
                stream=False,
            )
        except APITimeoutError:
            raise ProviderError("provider_timeout") from None
        except APIConnectionError:
            raise ProviderError("provider_connection") from None
        except APIStatusError as exc:
            delay = 0.0
            if exc.status_code == 429:
                try:
                    delay = max(0.0, float(exc.response.headers.get("retry-after", "0")))
                except ValueError:
                    pass
            raise ProviderError(
                "provider_credentials"
                if exc.status_code in {401, 403}
                else "provider_rate_limited"
                if exc.status_code == 429
                else "provider_failed",
                transient=exc.status_code == 429,
                retry_after=delay,
            ) from None
        if (
            not result.choices
            or result.choices[0].finish_reason != "stop"
            or not result.choices[0].message.content
        ):
            raise ProviderError("invalid_output")
        usage = result.usage
        return RawDrafts(
            result.choices[0].message.content,
            usage.prompt_tokens if usage else None,
            usage.completion_tokens if usage else None,
        )
