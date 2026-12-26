import json
from unittest.mock import AsyncMock

import pytest

from app.agents.repository_understanding import (
    RepositoryUnderstandingAgent,
)
from app.models.repository import RepositoryUnderstanding


@pytest.fixture
def mock_llm_provider():
    return AsyncMock()


@pytest.fixture
def repository_understanding():
    return RepositoryUnderstanding(
        project_summary="A sample Python application",
        primary_language="Python",
        languages=["Python"],
        frameworks=["FastAPI"],
        architecture="A modular application",
        entry_points=["app/main.py"],
        important_modules=["app/main.py"],
        test_files=["tests/test_main.py"],
        test_commands=["pytest"],
        investigation_areas=["API business logic"],
    )


@pytest.mark.anyio
async def test_understand_repository_returns_structured_result(
    tmp_path,
    mock_llm_provider,
    repository_understanding,
):
    (tmp_path / "main.py").write_text(
        "def main():\n    return 'hello'\n",
        encoding="utf-8",
    )

    mock_llm_provider.generate_structured_output.return_value = (
        repository_understanding
    )

    agent = RepositoryUnderstandingAgent(mock_llm_provider)

    result = await agent.understand(str(tmp_path))

    call_kwargs = (
        mock_llm_provider.generate_structured_output.await_args.kwargs
    )

    assert call_kwargs["response_model"] is RepositoryUnderstanding

    prompt_data = json.loads(call_kwargs["user_prompt"])

    assert "repository_metadata" in prompt_data
    assert "source_files" in prompt_data
    assert "main.py" in prompt_data["source_files"]
    assert "def main()" in prompt_data["source_files"]["main.py"]
    assert result.primary_language == "Python"
    assert result.languages == ["Python"]
    assert result.frameworks == []
    assert result.entry_points == ["main.py"]
    assert result.test_files == []

    mock_llm_provider.generate_structured_output.assert_awaited_once()


@pytest.mark.anyio
async def test_understand_repository_raises_when_llm_returns_none(
    tmp_path,
    mock_llm_provider,
):
    (tmp_path / "main.py").write_text(
        "print('hello')",
        encoding="utf-8",
    )

    mock_llm_provider.generate_structured_output.return_value = None

    agent = RepositoryUnderstandingAgent(mock_llm_provider)

    with pytest.raises(ValueError, match="did not return"):
        await agent.understand(str(tmp_path))


@pytest.mark.anyio
async def test_understand_repository_rejects_invalid_path(
    mock_llm_provider,
):
    agent = RepositoryUnderstandingAgent(mock_llm_provider)

    with pytest.raises(ValueError, match="existing directory"):
        await agent.understand("/nonexistent/repository/path")

    mock_llm_provider.generate_structured_output.assert_not_awaited()
