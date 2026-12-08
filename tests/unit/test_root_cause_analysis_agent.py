
from unittest.mock import AsyncMock

import pytest

from app.agents.root_cause_analysis import RootCauseAnalysisAgent
from app.models.bug import BugFinding
from app.models.repository import RepositoryUnderstanding
from app.models.root_cause import RootCauseAnalysis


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


@pytest.fixture
def bug_finding():
    return BugFinding(
        title="Incorrect wallet balance",
        description="Wallet balance is not updated after payment",
        file_path="app/wallet.py",
        line_number=25,
        severity="high",
        evidence="Balance update is missing",
        expected_behavior="Balance should decrease after payment",
        actual_behavior="Balance remains unchanged",
    )


@pytest.mark.anyio
async def test_root_cause_analysis_returns_result(
    tmp_path,
    repository_understanding,
    bug_finding,
):
    app_directory = tmp_path / "app"
    app_directory.mkdir()

    wallet_file = app_directory / "wallet.py"
    wallet_file.write_text(
        "def process_payment(wallet, amount):\n"
        "    return wallet.balance\n",
        encoding="utf-8",
    )

    expected_result = RootCauseAnalysis(
        bug_title="Incorrect wallet balance",
        root_cause="The payment function never updates the wallet balance",
        affected_components=["wallet"],
        technical_explanation=(
            "The function returns the existing balance without "
            "subtracting the payment amount."
        ),
        contributing_factors=[
            "No balance update operation exists in the payment function"
        ],
    )

    mock_provider = AsyncMock()
    mock_provider.generate_structured_output.return_value = expected_result

    agent = RootCauseAnalysisAgent(mock_provider)

    result = await agent.analyze(
        repository_path=str(tmp_path),
        bug=bug_finding,
        repository_understanding=repository_understanding,
    )

    assert result == expected_result
    assert result.root_cause == expected_result.root_cause

    mock_provider.generate_structured_output.assert_awaited_once()

    call_arguments = mock_provider.generate_structured_output.await_args.kwargs

    assert call_arguments["response_model"] == RootCauseAnalysis


@pytest.mark.anyio
async def test_root_cause_analysis_raises_when_llm_returns_none(
    tmp_path,
    repository_understanding,
    bug_finding,
):
    mock_provider = AsyncMock()
    mock_provider.generate_structured_output.return_value = None

    agent = RootCauseAnalysisAgent(mock_provider)

    with pytest.raises(
        ValueError,
        match="The LLM did not return a root cause analysis result",
    ):
        await agent.analyze(
            repository_path=str(tmp_path),
            bug=bug_finding,
            repository_understanding=repository_understanding,
        )


@pytest.mark.anyio
async def test_root_cause_analysis_handles_missing_source_file(
    tmp_path,
    repository_understanding,
    bug_finding,
):
    expected_result = RootCauseAnalysis(
        bug_title="Incorrect wallet balance",
        root_cause="Insufficient source evidence",
        affected_components=["wallet"],
        technical_explanation=(
            "The affected source file could not be found."
        ),
    )

    mock_provider = AsyncMock()
    mock_provider.generate_structured_output.return_value = expected_result

    agent = RootCauseAnalysisAgent(mock_provider)

    result = await agent.analyze(
        repository_path=str(tmp_path),
        bug=bug_finding,
        repository_understanding=repository_understanding,
    )

    assert result == expected_result

    mock_provider.generate_structured_output.assert_awaited_once()
