
from unittest.mock import AsyncMock

import pytest

from app.agents.patch_generation import PatchGenerationAgent
from app.models.bug import BugFinding
from app.models.patch import ProposedPatch
from app.models.repository import RepositoryUnderstanding
from app.models.root_cause import RootCauseAnalysis


@pytest.mark.anyio
async def test_patch_generation_returns_proposed_patch(tmp_path):
    source_file = tmp_path / "app" / "wallet.py"
    source_file.parent.mkdir()
    source_file.write_text(
        "def deduct_balance(balance, amount):\n"
        "    return balance\n"
    )

    bug = BugFinding(
        title="Incorrect wallet balance",
        description="Balance is not reduced after payment",
        file_path="app/wallet.py",
        severity="high",
        evidence="The function returns the original balance",
        expected_behavior="Balance should decrease by the payment amount",
        actual_behavior="Balance remains unchanged",
    )

    root_cause = RootCauseAnalysis(
        bug_title=bug.title,
        root_cause="The function never subtracts the amount",
        affected_components=["wallet"],
        technical_explanation="The function returns balance directly",
    )

    understanding = RepositoryUnderstanding(
        project_summary="A payment processing service",
        primary_language="Python",
        languages=["Python"],
        frameworks=["FastAPI"],
        architecture="Modular backend application",
        entry_points=["app/main.py"],
        important_modules=["app/wallet.py"],
        test_files=["tests/test_wallet.py"],
        test_commands=["python -m pytest"],
        investigation_areas=["Wallet operations"],
    )

    expected_patch = ProposedPatch(
        bug_title=bug.title,
        file_path="app/wallet.py",
        explanation="Subtract the payment amount from the balance",
        original_code=(
            "def deduct_balance(balance, amount):\n"
            "    return balance\n"
        ),
        patched_code=(
            "def deduct_balance(balance, amount):\n"
            "    return balance - amount\n"
        ),
        diff=(
            "--- a/app/wallet.py\n"
            "+++ b/app/wallet.py\n"
            "@@ -1,2 +1,2 @@\n"
            " def deduct_balance(balance, amount):\n"
            "-    return balance\n"
            "+    return balance - amount\n"
        ),
    )

    llm_provider = AsyncMock()
    llm_provider.generate_structured_output.return_value = expected_patch

    agent = PatchGenerationAgent(llm_provider)

    result = await agent.generate(
        repository_path=str(tmp_path),
        bug=bug,
        root_cause=root_cause,
        repository_understanding=understanding,
    )

    assert result == expected_patch
    assert result.patched_code != result.original_code

    llm_provider.generate_structured_output.assert_awaited_once()


@pytest.mark.anyio
async def test_patch_generation_rejects_unexpected_file(tmp_path):
    source_file = tmp_path / "app" / "wallet.py"
    source_file.parent.mkdir()
    source_file.write_text("def deduct_balance(balance, amount):\n    return balance\n")

    bug = BugFinding(
        title="Incorrect wallet balance",
        description="Balance is not reduced after payment",
        file_path="app/wallet.py",
        severity="high",
        evidence="The function returns the original balance",
        expected_behavior="Balance should decrease",
        actual_behavior="Balance remains unchanged",
    )

    root_cause = RootCauseAnalysis(
        bug_title=bug.title,
        root_cause="The amount is never subtracted",
        affected_components=["wallet"],
        technical_explanation="The function returns the original balance",
    )

    understanding = RepositoryUnderstanding(
        project_summary="Payment service",
        primary_language="Python",
        languages=["Python"],
        frameworks=["FastAPI"],
        architecture="Modular application",
        entry_points=["app/main.py"],
        important_modules=["app/wallet.py"],
        test_files=["tests/test_wallet.py"],
        test_commands=["python -m pytest"],
        investigation_areas=["Wallet operations"],
    )

    invalid_patch = ProposedPatch(
        bug_title=bug.title,
        file_path="app/payment.py",
        explanation="Incorrect target",
        original_code="",
        patched_code="",
        diff="",
    )

    llm_provider = AsyncMock()
    llm_provider.generate_structured_output.return_value = invalid_patch

    agent = PatchGenerationAgent(llm_provider)

    with pytest.raises(ValueError, match="unexpected file"):
        await agent.generate(
            repository_path=str(tmp_path),
            bug=bug,
            root_cause=root_cause,
            repository_understanding=understanding,
        )


@pytest.mark.anyio
async def test_patch_generation_rejects_path_traversal(tmp_path):
    bug = BugFinding(
        title="Invalid path",
        description="Test path validation",
        file_path="../outside.py",
        severity="low",
        evidence="Test evidence",
        expected_behavior="Safe path",
        actual_behavior="Unsafe path",
    )

    root_cause = RootCauseAnalysis(
        bug_title=bug.title,
        root_cause="Test root cause",
        affected_components=["test"],
        technical_explanation="Test explanation",
    )

    understanding = RepositoryUnderstanding(
        project_summary="Test project",
        primary_language="Python",
        languages=["Python"],
        frameworks=[],
        architecture="Test architecture",
        entry_points=[],
        important_modules=[],
        test_files=[],
        test_commands=[],
        investigation_areas=[],
    )

    llm_provider = AsyncMock()
    agent = PatchGenerationAgent(llm_provider)

    with pytest.raises(ValueError, match="Invalid repository file path"):
        await agent.generate(
            repository_path=str(tmp_path),
            bug=bug,
            root_cause=root_cause,
            repository_understanding=understanding,
        )

    llm_provider.generate_structured_output.assert_not_awaited()
