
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
