
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

from app.llm.gemini_provider import GeminiProvider
from app.models.bug import BugFinding


def test_gemini_provider_generates_structured_output(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-api-key")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")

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
    mock_response.parsed = expected_result
    mock_response.usage_metadata = None

    mock_client = MagicMock()
    mock_client.aio.models.generate_content = AsyncMock(
        return_value=mock_response,
    )

    try:
        with patch(
            "app.llm.gemini_provider.genai.Client",
            return_value=mock_client,
        ) as mock_gemini:
            provider = GeminiProvider()

            result = asyncio.run(
                provider.generate_structured_output(
                    system_prompt="You are a bug detection agent.",
                    user_prompt="Analyze this code.",
                    response_model=BugFinding,
                )
            )

        assert result == expected_result

        mock_gemini.assert_called_once_with(api_key="test-api-key")

        mock_client.aio.models.generate_content.assert_awaited_once()

        call_kwargs = (
            mock_client.aio.models.generate_content.await_args.kwargs
        )

        assert call_kwargs["model"] == "test-model"
        assert call_kwargs["contents"] == "Analyze this code."

        config = call_kwargs["config"]

        assert config.system_instruction == (
            "You are a bug detection agent."
        )
        assert config.response_mime_type == "application/json"
        assert config.response_schema is BugFinding
        assert config.max_output_tokens == 4096

    finally:
        get_settings.cache_clear()


def test_gemini_provider_reports_usage_to_callback(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-api-key")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")

    from app.core.config import get_settings

    get_settings.cache_clear()
    usage = MagicMock(
        prompt_token_count=123,
        candidates_token_count=45,
        total_token_count=168,
    )
    mock_response = MagicMock()
    mock_response.parsed = BugFinding(
        title="Incorrect wallet balance",
        description="Balance is not updated",
        file_path="app/wallet.py",
        severity="high",
        evidence="Missing balance update",
        expected_behavior="Balance decreases",
        actual_behavior="Balance remains unchanged",
    )
    mock_response.usage_metadata = usage
    mock_client = MagicMock()
    mock_client.aio.models.generate_content = AsyncMock(
        return_value=mock_response,
    )
    observed_usage = []

    try:
        with patch(
            "app.llm.gemini_provider.genai.Client",
            return_value=mock_client,
        ):
            provider = GeminiProvider(usage_callback=observed_usage.append)
            result = asyncio.run(
                provider.generate_structured_output(
                    system_prompt="System",
                    user_prompt="User",
                    response_model=BugFinding,
                    operation="benchmark_test",
                )
            )

        assert result == mock_response.parsed
        assert len(observed_usage) == 1
        assert observed_usage[0].operation == "benchmark_test"
        assert observed_usage[0].model == "test-model"
        assert observed_usage[0].input_tokens == 123
        assert observed_usage[0].output_tokens == 45
        assert observed_usage[0].total_tokens == 168
    finally:
        get_settings.cache_clear()
