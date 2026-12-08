import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

from app.llm.openai_provider import OpenAIProvider
from app.models.bug import BugFinding


def test_openai_provider_generates_structured_output(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-api-key")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")

    from app.core.config import get_settings

    get_settings.cache_clear()

    expected_result = BugFinding(
        title="Incorrect wallet balance",
        description="Balance is not updated after payment",
        file_path="app/wallet.py",
        severity="high",
        evidence="Missing balance update",
        expected_behavior="Balance decreases after payment",
        actual_behavior="Balance remains unchanged",
    )

    mock_response = MagicMock()
    mock_response.output_parsed = expected_result

    mock_client = MagicMock()
    mock_client.responses.parse = AsyncMock(
        return_value=mock_response,
    )

    with patch(
        "app.llm.openai_provider.AsyncOpenAI",
        return_value=mock_client,
    ) as mock_openai:
        provider = OpenAIProvider()

        result = asyncio.run(
            provider.generate_structured_output(
                system_prompt="You are a bug detection agent.",
                user_prompt="Analyze this code.",
                response_model=BugFinding,
            )
        )

    assert result == expected_result

    mock_openai.assert_called_once_with(api_key="test-api-key")

    mock_client.responses.parse.assert_awaited_once_with(
        model="test-model",
        input=[
            {
                "role": "system",
                "content": "You are a bug detection agent.",
            },
            {
                "role": "user",
                "content": "Analyze this code.",
            },
        ],
        text_format=BugFinding,
    )

    get_settings.cache_clear()