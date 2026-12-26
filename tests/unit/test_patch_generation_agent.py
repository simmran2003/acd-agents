
from unittest.mock import AsyncMock

import pytest

from app.agents.patch_generation import PatchGenerationAgent
from app.models.bug import BugFinding
from app.models.patch import PatchChange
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

    patch_change = PatchChange(
        explanation="Subtract the payment amount from the balance",
        original_code="    return balance\n",
        patched_code="    return balance - amount\n",
    )

    llm_provider = AsyncMock()
    llm_provider.generate_structured_output.return_value = patch_change

    agent = PatchGenerationAgent(llm_provider)

    result = await agent.generate(
        repository_path=str(tmp_path),
        bug=bug,
        root_cause=root_cause,
    )

    assert result.bug_title == bug.title
    assert result.file_path == bug.file_path
    assert result.original_code == patch_change.original_code
    assert result.patched_code == patch_change.patched_code
    assert result.diff.startswith("--- a/app/wallet.py\n")
    assert result.patched_code != result.original_code

    llm_provider.generate_structured_output.assert_awaited_once()
    call_arguments = llm_provider.generate_structured_output.await_args.kwargs
    assert call_arguments["response_model"] is PatchChange
    assert "return the complete file" not in (
        call_arguments["system_prompt"].lower()
    )
    assert "return only the smallest unique exact original code block" in (
        call_arguments["system_prompt"].lower()
    )


@pytest.mark.anyio
async def test_patch_generation_rejects_nonmatching_original_code(tmp_path):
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

    invalid_patch = PatchChange(
        explanation="Incorrect target",
        original_code="missing code",
        patched_code="updated code",
    )

    llm_provider = AsyncMock()
    llm_provider.generate_structured_output.return_value = invalid_patch

    agent = PatchGenerationAgent(llm_provider)

    with pytest.raises(ValueError, match="match exactly once"):
        await agent.generate(
            repository_path=str(tmp_path),
            bug=bug,
            root_cause=root_cause,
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

    llm_provider = AsyncMock()
    agent = PatchGenerationAgent(llm_provider)

    with pytest.raises(ValueError, match="Invalid repository file path"):
        await agent.generate(
            repository_path=str(tmp_path),
            bug=bug,
            root_cause=root_cause,
        )

    llm_provider.generate_structured_output.assert_not_awaited()
