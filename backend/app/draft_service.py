import asyncio
import secrets
import time
from dataclasses import replace

from pydantic import ValidationError

from app.config import settings
from app.draft_validation import validate
from app.providers.ai.base import DraftProvider, DraftRequest, Drafts, ProviderError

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
            return validate(raw.content, request.notes)
        except (ValueError, ValidationError):
            continue
        except TimeoutError:
            failure = ProviderError("provider_timeout", transient=True)
        except ProviderError as exc:
            failure = exc
        if not failure.transient and failure.code != "invalid_output":
            raise failure
        if failure.transient and attempt + 1 < config.ai_max_attempts:
            delay = max(0.1 * (2**attempt), failure.retry_after)
            if time.monotonic() + delay >= deadline:
                break
            await asyncio.sleep(delay)
    raise ProviderError("generation_unavailable")
