
import json
from unittest.mock import AsyncMock

import pytest

from app.agents.bug_detection import BugDetectionAgent
from app.models.bug import BugDetectionResult, BugFinding
from app.models.repository import RepositoryUnderstanding


@pytest.fixture
def repository_understanding():
    return RepositoryUnderstanding(
        project_summary="A payment processing service",
        primary_language="Python",
        languages=["Python"],
        frameworks=["FastAPI"],
        architecture="Modular backend application",
        entry_points=["app/main.py"],
        important_modules=["app/payments"],
        test_files=["tests/test_payments.py"],
        test_commands=["python -m pytest"],
        investigation_areas=["Payment processing"],
    )


@pytest.mark.anyio
async def test_bug_detection_returns_findings(
    tmp_path,
    repository_understanding,
):
    app_directory = tmp_path / "app"
    app_directory.mkdir()

    (app_directory / "main.py").write_text(
        "def process_payment(amount):\n"
        "    return amount\n",
        encoding="utf-8",
    )

    tests_directory = tmp_path / "tests"
    tests_directory.mkdir()

    (tests_directory / "test_payments.py").write_text(
        "def test_payment():\n"
        "    assert True\n",
        encoding="utf-8",
    )

    expected_result = BugDetectionResult(
        bugs=[
            BugFinding(
                title="Incorrect payment processing",
                description="Payment amount is not deducted",
                file_path="app/main.py",
                line_number=2,
                severity="high",
                evidence="The function returns the amount without processing it",
                expected_behavior="Payment should be deducted",
                actual_behavior="The original amount is returned",
            )
        ],
        analysis_summary="Found one functional bug",
    )

    mock_provider = AsyncMock()
    mock_provider.generate_structured_output.return_value = expected_result

    agent = BugDetectionAgent(mock_provider)

    result = await agent.detect(
        repository_path=str(tmp_path),
        repository_understanding=repository_understanding,
    )

    assert result == expected_result
    assert len(result.bugs) == 1

    mock_provider.generate_structured_output.assert_awaited_once()

    call_arguments = mock_provider.generate_structured_output.await_args.kwargs

    assert call_arguments["response_model"] == BugDetectionResult

    prompt_data = json.loads(call_arguments["user_prompt"])

    assert "repository_understanding" in prompt_data
    assert "source_files" in prompt_data
    assert "app/main.py" in prompt_data["source_files"]


@pytest.mark.anyio
async def test_bug_detection_allows_no_findings(
    tmp_path,
    repository_understanding,
):
    expected_result = BugDetectionResult(
        bugs=[],
        analysis_summary="No functional bugs identified",
    )

    mock_provider = AsyncMock()
    mock_provider.generate_structured_output.return_value = expected_result

    agent = BugDetectionAgent(mock_provider)

    result = await agent.detect(
        repository_path=str(tmp_path),
        repository_understanding=repository_understanding,
    )

    assert result.bugs == []
    assert result.analysis_summary == "No functional bugs identified"


@pytest.mark.anyio
async def test_bug_detection_raises_when_llm_returns_none(
    tmp_path,
    repository_understanding,
):
    mock_provider = AsyncMock()
    mock_provider.generate_structured_output.return_value = None

    agent = BugDetectionAgent(mock_provider)

    with pytest.raises(
        ValueError,
        match="The LLM did not return a bug detection result",
    ):
        await agent.detect(
            repository_path=str(tmp_path),
            repository_understanding=repository_understanding,
        )
