
from app.core.config import get_settings


def test_settings_load_from_environment(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-api-key")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")

    get_settings.cache_clear()

    try:
        settings = get_settings()

        assert settings.gemini_api_key.get_secret_value() == "test-api-key"
        assert settings.gemini_model == "test-model"

    finally:
        get_settings.cache_clear()
