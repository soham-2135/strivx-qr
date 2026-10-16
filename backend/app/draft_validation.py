import itertools
import re
import unicodedata

from app.config import settings
from app.providers.ai.base import Drafts

CONTACT = re.compile(
    r"(?:https?://|www\.|\b[\w.-]+\.[^\W\d_]{2,}\b|[\w.+-]+@[\w.-]+\.[^\W\d_]{2,}|(?:\+?\d[\d\s().-]{7,}\d))",
    re.I,
)
META = re.compile(
    r"\b(?:AI|artificial intelligence|language model|cannot assist|can't assist|as an assistant|here are (?:three|3)|generated review)\b",
    re.I,
)


def words(text: str) -> list[str]:
    # Combining marks belong to their letter (for example Devanagari matras).
    # A plain \w regex drops these and inflates both lengths and similarity.
    tokens: list[str] = []
    current = ""
    for char in text.casefold():
        category = unicodedata.category(char)
        if category[0] in {"L", "N"} or (current and category[0] == "M"):
            current += char
        elif current:
            tokens.append(current)
            current = ""
    if current:
        tokens.append(current)
    return tokens


def trigrams(tokens: list[str]) -> set[tuple[str, ...]]:
    return {tuple(tokens[index : index + 3]) for index in range(max(0, len(tokens) - 2))}


def validate(content: str, notes: str = "") -> Drafts:
    result = Drafts.model_validate_json(content)
    counts: list[int] = []
    token_sets: list[list[str]] = []
    for draft in result.drafts:
        draft.text = "".join(
            char
            for char in draft.text
            if unicodedata.category(char) not in {"Cc", "Cf"} or char in "\n\t"
        ).strip()
        tokens = words(draft.text)
        if (
            not 15 <= len(tokens) <= 120
            or CONTACT.search(draft.text)
            or META.search(draft.text)
            or "#" in draft.text
        ):
            raise ValueError("Unsafe or invalid draft")
        if any(unicodedata.category(char) == "So" for char in draft.text) and not any(
            unicodedata.category(char) == "So" for char in notes
        ):
            raise ValueError("Unrequested symbols")
        counts.append(len(tokens))
        token_sets.append(tokens)
    for left, right in itertools.combinations(token_sets, 2):
        first, second = trigrams(left), trigrams(right)
        if (
            left[:3] == right[:3]
            or len(first & second) / max(1, len(first | second)) > settings().similarity_max
        ):
            raise ValueError("Drafts too similar")
    if max(counts) / min(counts) <= 1.15:
        raise ValueError("Insufficient length spread")
    return result
