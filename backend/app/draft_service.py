import asyncio
import json
import logging
import secrets
import time
from dataclasses import replace

from pydantic import ValidationError

from app.config import settings
from app.draft_validation import validate
from app.providers.ai.base import DraftProvider, DraftRequest, Drafts, ProviderError, RawDrafts

log = logging.getLogger("strivx.ai")


def record_attempt(started: float, outcome: str, raw: RawDrafts | None = None) -> None:
    config = settings()
    log.info(
        json.dumps(
            {
                "event": "ai_attempt",
                "provider": config.ai_provider,
                "model": config.ai_model,
                "latency_ms": round((time.monotonic() - started) * 1000),
                "outcome": outcome,
                "input_tokens": raw.input_tokens if raw else None,
                "output_tokens": raw.output_tokens if raw else None,
            }
        )
    )


STYLE_POOLS = [
    ["brief and direct", "short and considered", "compact personal impression"],
    ["natural conversational voice", "calm everyday language", "thoughtful informal perspective"],
    [
        "reflective and longer",
        "measured detailed account using only supplied facts",
        "unhurried personal reflection",
    ],
]
OPENINGS = ["Amazing", "I recently", "Absolutely", "From the moment", "Hands down", "I had"]


async def generate(provider: DraftProvider, request: DraftRequest) -> Drafts:
    config = settings()
    deadline = time.monotonic() + config.ai_total_timeout_seconds
    for attempt in range(config.ai_max_attempts):
        started = time.monotonic()
        raw = None
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        revised = replace(
            request,
            styles=[secrets.choice(pool) for pool in STYLE_POOLS],
            avoid_openings=secrets.SystemRandom().sample(OPENINGS, 3),
        )
        try:
            timeout = min(config.ai_attempt_timeout_seconds, remaining)
            async with asyncio.timeout(timeout):
                raw = await provider.generate(revised, timeout=timeout)
            result = validate(raw.content, request.notes)
            record_attempt(started, "success", raw)
            return result
        except (ValueError, ValidationError):
            record_attempt(started, "invalid_output", raw)
            continue
        except TimeoutError:
            failure = ProviderError("provider_timeout")
        except ProviderError as exc:
            failure = exc
        except asyncio.CancelledError:
            record_attempt(started, "cancelled", raw)
            raise
        except Exception:
            failure = ProviderError("provider_failed")
        record_attempt(started, failure.code, raw)
        if not failure.transient and failure.code != "invalid_output":
            raise failure
        if failure.transient and attempt + 1 < config.ai_max_attempts:
            delay = max(0.1 * (2**attempt), failure.retry_after)
            if time.monotonic() + delay >= deadline:
                break
            await asyncio.sleep(delay)
    raise ProviderError("generation_unavailable")
