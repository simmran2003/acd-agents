import pytest

from app.agents.patch_validation import PatchValidationAgent
from app.models.bug import BugFinding
from app.models.patch import ProposedPatch
from app.sandbox.test_command import resolve_test_command


@pytest.mark.anyio
async def test_validate_patch_returns_passed_for_valid_patch(tmp_path):
    source_file = tmp_path / "wallet.py"
    source_file.write_text(
        "def get_balance():\n    return 100\n"
    )

    bug = BugFinding(
        title="Incorrect wallet balance",
        description="Wallet balance is calculated incorrectly",
        file_path="wallet.py",
        severity="high",
        evidence="The balance calculation returns an incorrect value",
        expected_behavior="Return the correct wallet balance",
        actual_behavior="Returns an incorrect wallet balance",
    )

    patch = ProposedPatch(
        bug_title=bug.title,
        file_path="wallet.py",
        explanation="Correct the balance calculation",
        original_code="return 100",
        patched_code="return 200",
        diff="- return 100\n+ return 200",
    )

    agent = PatchValidationAgent()

    result = await agent.validate(
        repository_path=str(tmp_path),
        bug=bug,
        patch=patch,
    )

    assert result.passed is False
    assert result.status == "not_run"
    assert result.bug_title == bug.title
    assert result.tests_run == []
    assert result.tests_passed == 0
    assert result.tests_failed == 0
    assert result.failure_details == []
    assert "have not been executed" in result.summary


@pytest.mark.anyio
async def test_validate_patch_rejects_mismatched_bug_and_file(tmp_path):
    source_file = tmp_path / "wallet.py"
    source_file.write_text("def get_balance():\n    return 100\n")

    bug = BugFinding(
        title="Incorrect wallet balance",
        description="Wallet balance is calculated incorrectly",
        file_path="wallet.py",
        severity="high",
        evidence="Incorrect calculation",
        expected_behavior="Return correct balance",
        actual_behavior="Returns incorrect balance",
    )

    patch = ProposedPatch(
        bug_title="Incorrect payment status",
        file_path="payment.py",
        explanation="Fix payment status",
        original_code="return 100",
        patched_code="return 200",
        diff="- return 100\n+ return 200",
    )

    agent = PatchValidationAgent()

    result = await agent.validate(str(tmp_path), bug, patch)

    assert result.passed is False
    assert "Patch references a different bug" in result.failure_details
    assert "Patch targets an unexpected file" in result.failure_details


@pytest.mark.anyio
async def test_validate_patch_rejects_empty_patch_content(tmp_path):
    source_file = tmp_path / "wallet.py"
    source_file.write_text("def get_balance():\n    return 100\n")

    bug = BugFinding(
        title="Incorrect wallet balance",
        description="Wallet balance is calculated incorrectly",
        file_path="wallet.py",
        severity="high",
        evidence="Incorrect calculation",
        expected_behavior="Return correct balance",
        actual_behavior="Returns incorrect balance",
    )

    patch = ProposedPatch(
        bug_title=bug.title,
        file_path="wallet.py",
        explanation="Fix wallet balance",
        original_code=" ",
        patched_code=" ",
        diff=" ",
    )

    agent = PatchValidationAgent()

    result = await agent.validate(str(tmp_path), bug, patch)

    assert result.passed is False
    assert len(result.failure_details) == 4
    assert "Original code and patched code are identical" in result.failure_details
    assert "Patch does not contain the original code" in result.failure_details
    assert "Patch does not contain the proposed replacement code" in result.failure_details
    assert "Patch does not contain a unified diff" in result.failure_details


@pytest.mark.anyio
async def test_unsupported_test_command_is_reported_as_not_run(tmp_path):
    (tmp_path / "wallet.py").write_text(
        "def get_balance():\n    return 100\n"
    )

    bug = BugFinding(
        title="Incorrect wallet balance",
        description="Wallet balance is calculated incorrectly",
        file_path="wallet.py",
        severity="high",
        evidence="The balance calculation returns an incorrect value",
        expected_behavior="Return the correct wallet balance",
        actual_behavior="Returns an incorrect wallet balance",
    )
    patch = ProposedPatch(
        bug_title=bug.title,
        file_path=bug.file_path,
        explanation="Correct the balance calculation",
        original_code="return 100",
        patched_code="return 200",
        diff="- return 100\n+ return 200",
    )

    result = await PatchValidationAgent().validate(
        str(tmp_path),
        bug,
        patch,
        test_commands=["npm test"],
    )

    assert result.status == "not_run"
    assert result.passed is False
    assert result.tests_run == []
    assert result.failure_details == [
        "Detected test commands are not supported by the sandbox."
    ]


def test_resolve_test_command_accepts_python_pytest_invocations():
    assert resolve_test_command(["python -m pytest"]) == [
        "python",
        "-m",
        "pytest",
        "-q",
    ]
