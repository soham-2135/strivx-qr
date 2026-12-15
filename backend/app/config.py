import base64
import ipaddress
import re
from functools import lru_cache
from typing import Literal, Self
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore", hide_input_in_errors=True)
    app_env: Literal["development", "test", "production"] = "development"
    brand: str = "StrivX"
    public_base_url: str = "http://localhost:18080"
    contact_email: str = ""
    default_currency: Literal["INR"] = "INR"
    database_url: SecretStr
    session_secret: SecretStr
    totp_encryption_key: SecretStr
    ai_provider: Literal["groq", "openai", "fake"] = "groq"
    ai_model: str = Field(
        default="openai/gpt-oss-20b", min_length=1, max_length=200, pattern=r"^\S+$"
    )
    groq_api_key: SecretStr = SecretStr("")
    openai_api_key: SecretStr = SecretStr("")
    turnstile_enabled: bool = False
    turnstile_mode: Literal["always", "risk"] = "always"
    turnstile_site_key: str = ""
    turnstile_secret_key: SecretStr = SecretStr("")
    ip_risk_enabled: bool = False
    ip_risk_provider: Literal["none", "ipinfo_privacy"] = "none"
    ipinfo_token: SecretStr = SecretStr("")
    risk_action: Literal["allow", "log_only", "challenge", "throttle", "reject_repeated"] = (
        "log_only"
    )
    risk_outage_action: Literal["allow", "log_only", "challenge", "throttle"] = "log_only"
    risk_throttle_seconds: int = Field(default=5, ge=1, le=30)
    risk_reject_threshold: int = Field(default=30, ge=10)
    customer_session_hours: int = Field(default=24, ge=1, le=48)
    customer_session_window_seconds: int = Field(default=600, ge=30, le=3600)
    customer_fresh_session_limit: int = Field(default=12, ge=1, le=10000)
    customer_session_request_limit: int = Field(default=5, ge=1, le=10000)
    customer_session_action: Literal["allow", "log_only", "challenge", "throttle"] = "log_only"
    sector_suggestions_daily_limit: int = Field(default=10, ge=1, le=100)
    session_idle_minutes: int = Field(default=30, ge=1, le=1440)
    session_absolute_hours: int = Field(default=12, ge=1, le=168)
    ai_max_attempts: int = Field(default=3, ge=1, le=3)
    ai_attempt_timeout_seconds: float = Field(default=12, gt=0, le=30)
    ai_total_timeout_seconds: float = Field(default=30, gt=0, le=60)
    ai_temperature: float = Field(default=0.9, gt=0, le=2)
    ai_max_tokens: int = Field(default=2048, ge=512, le=4096)
    similarity_max: float = Field(default=0.35, gt=0, lt=1)
    generation_ip_limit: int = Field(default=5, ge=1)
    generation_slug_limit: int = Field(default=50, ge=1)
    generation_window_seconds: int = Field(default=600, ge=1)
    global_daily_call_limit: int = Field(default=1000, ge=1)
    global_daily_generation_limit: int | None = Field(default=None, ge=2, le=1_000_000)
    business_daily_generation_limit: int = Field(default=50, ge=1, le=999_999)
    resolution_ip_limit: int = Field(default=60, ge=1)
    resolution_window_seconds: int = Field(default=60, ge=1)
    trusted_proxies: list[str] = []
    allowed_origins: list[str] = ["http://localhost:5173", "http://localhost:18080"]
    google_hosts: list[str] = [
        "search.google.com",
        "g.page",
        "maps.app.goo.gl",
        "www.google.com",
        "google.com",
        "g.co",
    ]
    logo_directory: str = "../uploads"
    web_concurrency: int = 1
    demo_data: bool = False

    @model_validator(mode="after")
    def secure(self) -> Self:
        from cryptography.fernet import Fernet

        if self.ip_risk_enabled and (
            self.ip_risk_provider == "none" or not self.ipinfo_token.get_secret_value()
        ):
            raise ValueError("IP risk detection requires a selected provider and its token")
        if (
            "challenge" in {self.risk_action, self.risk_outage_action, self.customer_session_action}
            and not self.turnstile_enabled
        ):
            raise ValueError("Challenge risk actions require configured Turnstile")

        if self.turnstile_enabled:
            if not self.turnstile_site_key or not self.turnstile_secret_key.get_secret_value():
                raise ValueError("Enabled Turnstile requires site and secret keys")
            if self.app_env == "production" and (
                self.turnstile_site_key.startswith(("1x", "2x", "3x"))
                or self.turnstile_secret_key.get_secret_value().startswith(("1x", "2x", "3x"))
            ):
                raise ValueError("Turnstile test keys are forbidden in production")

        if self.global_daily_generation_limit is None:
            if self.app_env == "production":
                raise ValueError("Production requires GLOBAL_DAILY_GENERATION_LIMIT")
            self.global_daily_generation_limit = 100
        if self.business_daily_generation_limit >= self.global_daily_generation_limit:
            raise ValueError("BUSINESS_DAILY_GENERATION_LIMIT must be below the global daily limit")

        if not self.database_url.get_secret_value().startswith("postgresql+psycopg://"):
            raise ValueError("DATABASE_URL must use PostgreSQL with psycopg")
        if len(self.session_secret.get_secret_value()) < 32:
            raise ValueError("SESSION_SECRET must contain at least 32 random characters")
        Fernet(self.totp_encryption_key.get_secret_value().encode())
        if self.web_concurrency != 1:
            raise ValueError("In-process limits require exactly one worker")
        if self.app_env == "production":
            if self.ai_provider == "fake" or self.demo_data:
                raise ValueError("Fake provider and demo data are forbidden in production")
            if not self.public_base_url.startswith("https://") or not self.contact_email:
                raise ValueError("Production requires HTTPS PUBLIC_BASE_URL and CONTACT_EMAIL")
            if self.ai_provider != "openai" or not self.openai_api_key.get_secret_value():
                raise ValueError("Production requires AI_PROVIDER=openai and OPENAI_API_KEY")
            if "ai_model" not in self.model_fields_set or self.ai_model.startswith("openai/"):
                raise ValueError("Production requires an explicit OpenAI AI_MODEL")
            base = urlsplit(self.public_base_url)
            if (
                base.scheme != "https"
                or not base.hostname
                or base.username is not None
                or base.password is not None
                or base.path not in {"", "/"}
                or base.query
                or base.fragment
                or base.port not in {None, 443}
            ):
                raise ValueError("Production PUBLIC_BASE_URL must be an HTTPS origin")
            try:
                ipaddress.ip_address(base.hostname)
            except ValueError:
                pass
            else:
                raise ValueError("Production requires a configured public domain")
            if "." not in base.hostname or base.hostname.endswith(
                (".localhost", ".test", ".invalid", ".example")
            ):
                raise ValueError("Production requires a configured public domain")
            origin = f"https://{base.netloc}"
            if origin not in self.allowed_origins or any(
                not value.startswith("https://") or value == "*" for value in self.allowed_origins
            ):
                raise ValueError(
                    "Production ALLOWED_ORIGINS must include the HTTPS public origin and no development origins"
                )
            if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", self.contact_email):
                raise ValueError("Production requires a valid CONTACT_EMAIL")
            if (
                len(set(self.session_secret.get_secret_value())) < 8
                or len(set(base64.urlsafe_b64decode(self.totp_encryption_key.get_secret_value())))
                < 16
            ):
                raise ValueError(
                    "Production requires independent random session and encryption secrets"
                )
        self.public_base_url = self.public_base_url.rstrip("/")
        return self


@lru_cache
def settings() -> Settings:
    return Settings()
