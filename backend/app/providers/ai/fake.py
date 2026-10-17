import asyncio
import json
from typing import Any

from app.providers.ai.base import DraftProvider, DraftRequest, ProviderError, RawDrafts

# Explicit test/offline-development fixture. Never selected as a fallback; production rejects it.
FIXTURE_DRAFTS = [
    {
        "style": "concise",
        "text": "My overall experience left me with a clear impression. This reflects my personal rating and the visit as I remember it.",
    },
    {
        "style": "conversational",
        "text": "Thinking about my experience, I would describe it in my own words rather than assume details that I have not shared. The rating I selected represents how I felt overall, and I would want anyone reading this to understand that it is only my perspective.",
    },
    {
        "style": "reflective",
        "text": "Looking back now, the most useful thing I can offer is an honest account of how the experience felt to me. I have chosen a rating based on that impression, without adding specifics I did not provide. Others may have a different experience, so this should be read as my individual perspective. Before sharing publicly, I would take a moment to make these words more personal and ensure they accurately represent what I actually experienced.",
    },
]


class FakeProvider(DraftProvider):
    def __init__(
        self, responses: list[str | ProviderError] | None = None, delay: float = 0
    ) -> None:
        self.responses = responses or []
        self.calls = 0
        self.delay = delay

    async def generate(self, request: DraftRequest, *, timeout: float) -> RawDrafts:
        index = self.calls
        self.calls += 1
        if self.delay:
            await asyncio.sleep(self.delay)
        response = (
            self.responses[min(index, len(self.responses) - 1)]
            if self.responses
            else json.dumps({"drafts": FIXTURE_DRAFTS})
        )
        if isinstance(response, ProviderError):
            raise response
        return RawDrafts(response)

    async def complete(
        self, system: str, data: str, schema: dict[str, Any], *, timeout: float
    ) -> RawDrafts:
        index = self.calls
        self.calls += 1
        if self.delay:
            await asyncio.sleep(self.delay)
        response = (
            self.responses[min(index, len(self.responses) - 1)]
            if self.responses
            else json.dumps(
                {
                    "topics": ["service", "communication"],
                    "attributes": ["clarity"],
                    "guidance": "Use only the customer's supplied experience, without assuming details.",
                }
            )
        )
        if isinstance(response, ProviderError):
            raise response
        return RawDrafts(response)
