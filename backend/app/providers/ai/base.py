from dataclasses import dataclass
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict, Field


class Draft(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    style: str = Field(min_length=1, max_length=80)
    text: str = Field(min_length=1, max_length=1800)


class Drafts(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    drafts: list[Draft] = Field(min_length=3, max_length=3)


# Keep the wire schema within the provider's documented basic subset. Count/length
# limits are enforced by Drafts after every call, regardless of provider behavior.
OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "drafts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"style": {"type": "string"}, "text": {"type": "string"}},
                "required": ["style", "text"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["drafts"],
    "additionalProperties": False,
}


@dataclass(frozen=True)
class DraftRequest:
    business_name: str
    category: str
    rating: int
    topics: list[str]
    notes: str
    language: str
    styles: list[str]
    avoid_openings: list[str]
    guidance: str = ""


@dataclass(frozen=True)
class RawDrafts:
    content: str
    input_tokens: int | None = None
    output_tokens: int | None = None


class ProviderError(Exception):
    def __init__(self, code: str, transient: bool = False, retry_after: float = 0) -> None:
        self.code = code
        self.transient = transient
        self.retry_after = retry_after
        super().__init__(code)


class DraftProvider(Protocol):
    async def generate(self, request: DraftRequest, *, timeout: float) -> RawDrafts: ...
    async def complete(
        self, system: str, data: str, schema: dict[str, Any], *, timeout: float
    ) -> RawDrafts: ...
