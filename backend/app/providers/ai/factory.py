from functools import lru_cache

from app.config import settings
from app.providers.ai.base import DraftProvider
from app.providers.ai.fake import FakeProvider


@lru_cache
def get_provider() -> DraftProvider:
    config = settings()
    if config.ai_provider == "fake":
        if config.app_env == "production":
            raise ValueError("FakeProvider forbidden in production")
        return FakeProvider()
    if config.ai_provider == "openai":
        if not config.openai_api_key.get_secret_value():
            raise ValueError("OPENAI_API_KEY is required when AI_PROVIDER=openai")
        from app.providers.ai.openai import OpenAIProvider

        return OpenAIProvider(config)
    if not config.groq_api_key.get_secret_value():
        raise ValueError("GROQ_API_KEY is required when AI_PROVIDER=groq")
    from app.providers.ai.groq import GroqProvider

    return GroqProvider(config)
