import asyncio
import json
import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from groq import APIConnectionError, APIStatusError, APITimeoutError

from app.config import Settings, settings
from app.draft_service import generate
from app.providers.ai.base import DraftRequest, ProviderError
from app.providers.ai.fake import FIXTURE_DRAFTS, FakeProvider
from app.providers.ai.groq import GroqProvider
from app.providers.ai.openai import OpenAIProvider


def request():
    return DraftRequest("Business", "Sector", 2, [], "PRIVATE_NOTES", "en", [], [])


@pytest.mark.parametrize(
    "status,code",
    [
        (401, "provider_credentials"),
        (403, "provider_credentials"),
        (429, "provider_rate_limited"),
        (500, "provider_failed"),
    ],
)
@pytest.mark.parametrize("provider", ["groq", "openai"])
def test_normalized_adapter_errors(provider, status, code, monkeypatch):
    response = httpx.Response(
        status,
        request=httpx.Request("POST", "https://api.example.test"),
        headers={"Retry-After": "2"},
    )
    if provider == "groq":
        adapter = GroqProvider(Settings(groq_api_key="synthetic"))
        monkeypatch.setattr(
            adapter.client.chat.completions,
            "create",
            AsyncMock(side_effect=APIStatusError("private error", response=response, body=None)),
        )
    else:
        adapter = OpenAIProvider(Settings(openai_api_key="synthetic"))
        monkeypatch.setattr(httpx.AsyncClient, "post", AsyncMock(return_value=response))
    with pytest.raises(ProviderError) as failure:
        asyncio.run(adapter.generate(request(), timeout=1))
    assert failure.value.code == code
    assert failure.value.transient is (status == 429)
    assert "private" not in str(failure.value)


@pytest.mark.parametrize("provider", ["groq", "openai"])
def test_adapters_same_response_and_usage(provider, monkeypatch):
    content = json.dumps({"drafts": FIXTURE_DRAFTS})
    if provider == "groq":
        adapter = GroqProvider(Settings(groq_api_key="synthetic"))
        mock = AsyncMock(
            return_value=SimpleNamespace(
                choices=[
                    SimpleNamespace(finish_reason="stop", message=SimpleNamespace(content=content))
                ],
                usage=SimpleNamespace(prompt_tokens=80, completion_tokens=100),
            )
        )
        monkeypatch.setattr(adapter.client.chat.completions, "create", mock)
    else:
        adapter = OpenAIProvider(Settings(openai_api_key="synthetic"))
        mock = AsyncMock(
            return_value=httpx.Response(
                200,
                json={
                    "choices": [{"finish_reason": "stop", "message": {"content": content}}],
                    "usage": {"prompt_tokens": 80, "completion_tokens": 100},
                },
            )
        )
        monkeypatch.setattr(httpx.AsyncClient, "post", mock)
    raw = asyncio.run(adapter.generate(request(), timeout=1))
    assert raw.content == content and (raw.input_tokens, raw.output_tokens) == (80, 100)
    arguments = mock.call_args.kwargs
    if provider == "openai":
        assert arguments["json"]["store"] is False
        arguments = arguments["json"]
    assert arguments["response_format"]["json_schema"]["strict"] is True
    assert "PRIVATE_NOTES" in arguments["messages"][1]["content"]


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"choices": []},
        {"choices": [{"finish_reason": "length", "message": {"content": "{}"}}]},
        {
            "choices": [
                {"finish_reason": "stop", "message": {"content": "{}", "refusal": "declined"}}
            ]
        },
    ],
)
def test_openai_malformed_and_refused(body, monkeypatch):
    monkeypatch.setattr(
        httpx.AsyncClient, "post", AsyncMock(return_value=httpx.Response(200, json=body))
    )
    with pytest.raises(ProviderError, match="invalid_output"):
        asyncio.run(
            OpenAIProvider(Settings(openai_api_key="synthetic")).generate(request(), timeout=1)
        )


def test_ambiguous_timeout_not_retried_and_logs_private(monkeypatch, caplog):
    caplog.set_level(logging.INFO)
    mock = AsyncMock(side_effect=httpx.ReadTimeout("PRIVATE_KEY_OR_NOTES"))
    monkeypatch.setattr(httpx.AsyncClient, "post", mock)
    with pytest.raises(ProviderError, match="provider_timeout"):
        asyncio.run(generate(OpenAIProvider(Settings(openai_api_key="synthetic")), request()))
    assert mock.call_count == 1
    assert '"event": "ai_attempt"' in caplog.text
    assert "PRIVATE" not in caplog.text


def test_success_telemetry_no_customer_text(caplog):
    caplog.set_level(logging.INFO)
    assert len(asyncio.run(generate(FakeProvider(), request())).drafts) == 3
    assert '"outcome": "success"' in caplog.text and "PRIVATE_NOTES" not in caplog.text
    assert settings().ai_provider == "fake"


@pytest.mark.parametrize("timeout", [True, False])
def test_groq_ambiguous_network_failure_not_retried(timeout, monkeypatch, caplog):
    caplog.set_level(logging.INFO)
    adapter = GroqProvider(Settings(groq_api_key="synthetic"))
    error = (
        APITimeoutError(request=httpx.Request("POST", "https://api.example.test"))
        if timeout
        else APIConnectionError(request=httpx.Request("POST", "https://api.example.test"))
    )
    mock = AsyncMock(side_effect=error)
    monkeypatch.setattr(adapter.client.chat.completions, "create", mock)
    with pytest.raises(
        ProviderError, match="provider_timeout" if timeout else "provider_connection"
    ):
        asyncio.run(generate(adapter, request()))
    assert mock.call_count == 1 and "PRIVATE_NOTES" not in caplog.text


@pytest.mark.parametrize(
    "choices",
    [
        [],
        [SimpleNamespace(finish_reason="length", message=SimpleNamespace(content="{}"))],
        [SimpleNamespace(finish_reason="stop", message=SimpleNamespace(content=None))],
    ],
)
def test_groq_rejects_incomplete_output(choices, monkeypatch):
    adapter = GroqProvider(Settings(groq_api_key="synthetic"))
    monkeypatch.setattr(
        adapter.client.chat.completions,
        "create",
        AsyncMock(return_value=SimpleNamespace(choices=choices)),
    )
    with pytest.raises(ProviderError, match="invalid_output"):
        asyncio.run(adapter.generate(request(), timeout=1))


@pytest.mark.parametrize("cancelled", [True, False])
def test_cancelled_or_unexpected_attempt_telemetry_sanitized(cancelled, caplog):
    caplog.set_level(logging.INFO)
    fake = FakeProvider()
    fake.generate = AsyncMock(
        side_effect=asyncio.CancelledError() if cancelled else RuntimeError("PRIVATE_PROVIDER_BODY")
    )
    with pytest.raises(asyncio.CancelledError if cancelled else ProviderError):
        asyncio.run(generate(fake, request()))
    assert fake.generate.call_count == 1
    assert (
        '"outcome": "cancelled"' if cancelled else '"outcome": "provider_failed"'
    ) in caplog.text
    assert "PRIVATE" not in caplog.text
