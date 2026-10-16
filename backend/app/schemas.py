import re
import uuid
from enum import IntEnum
from typing import Literal
from urllib.parse import parse_qs, urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.config import settings
from app.security import validate_password


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class DateRange(IntEnum):
    week = 7
    month = 30
    quarter = 90


class Login(Input):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class TOTPCode(Input):
    code: str = Field(pattern=r"^\d{6}$")


def google_url(value: str) -> str:
    if len(value) > 2048 or any(ord(char) < 33 for char in value) or "\\" in value:
        raise ValueError("Invalid Google review URL")
    try:
        url = urlsplit(value)
        if (
            url.scheme != "https"
            or url.hostname not in settings().google_hosts
            or "@" in url.netloc
            or re.fullmatch(r"[0-9.]+", url.hostname or "")
            or ":" in (url.hostname or "")
            or url.username
            or url.password
            or url.port not in {None, 443}
            or url.fragment
        ):
            raise ValueError("Invalid Google review URL")
        host = url.hostname
        if host == "search.google.com" and (
            url.path != "/local/writereview" or not parse_qs(url.query).get("placeid", [""])[0]
        ):
            raise ValueError("Use a write-review link with placeid")
        if host == "g.page" and not re.fullmatch(r"/(?:r/)?[A-Za-z0-9_-]+/review/?", url.path):
            raise ValueError("Use the business review link")
        if host in {"google.com", "www.google.com"} and not url.path.startswith("/maps"):
            raise ValueError("Use a Maps review link")
        if host in {"maps.app.goo.gl", "g.co"} and not re.fullmatch(r"/[A-Za-z0-9/_-]+", url.path):
            raise ValueError("Invalid short review link")
    except (ValueError, UnicodeError) as exc:
        raise ValueError("Invalid Google review URL") from exc
    return value


class BusinessInput(Input):
    name: str = Field(min_length=1, max_length=100)
    category_id: uuid.UUID
    google_review_url: str = Field(max_length=2048)
    google_url_verified: bool = False
    topics: list[str] | None = Field(default=None, max_length=12)
    accent_colour: str = Field(default="#11665b", pattern=r"^#[0-9a-fA-F]{6}$")
    language: str = Field(default="en", pattern=r"^[a-z]{2,3}(?:-[A-Z]{2})?$")
    status: Literal["inactive", "active", "suspended"] = "inactive"
    _url = field_validator("google_review_url")(google_url)

    @field_validator("topics")
    @classmethod
    def clean_topics(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return value
        result = [topic.strip() for topic in value]
        if any(not topic or len(topic) > 40 for topic in result) or len(
            {topic.casefold() for topic in result}
        ) != len(result):
            raise ValueError("Topics must be distinct and 1–40 characters")
        return result


class StateChange(Input):
    status: Literal["inactive", "active", "suspended", "archived"]
    confirmed: Literal[True]
    reason: str = Field(default="", max_length=300)


class UserInput(Input):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)
    email: str = Field(pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$", max_length=254)
    password: str = Field(max_length=128)
    role: Literal["admin", "super_admin"]
    _password = field_validator("password")(validate_password)


class Confirm(Input):
    confirmed: Literal[True]
