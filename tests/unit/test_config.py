from app.core.config import get_settings


def test_settings_load_from_environment(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-api-key")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")

    get_settings.cache_clear()

    settings = get_settings()

    assert settings.openai_api_key.get_secret_value() == "test-api-key"
    assert settings.openai_model == "test-model"

    get_settings.cache_clear()