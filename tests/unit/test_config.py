
import pytest
from pydantic import ValidationError

from app.core.config import get_settings


def test_settings_load_from_environment(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-api-key")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")

    get_settings.cache_clear()

    try:
        settings = get_settings()

        assert settings.gemini_api_key.get_secret_value() == "test-api-key"
        assert settings.gemini_model == "test-model"
        assert settings.gemini_max_output_tokens == 4096

    finally:
        get_settings.cache_clear()


def test_settings_reject_nonpositive_output_token_limit(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-api-key")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")
    monkeypatch.setenv("GEMINI_MAX_OUTPUT_TOKENS", "0")

    get_settings.cache_clear()

    try:
        with pytest.raises(ValidationError):
            get_settings()
    finally:
        get_settings.cache_clear()
