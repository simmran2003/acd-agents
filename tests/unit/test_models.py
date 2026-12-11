import pytest
from pydantic import ValidationError

from app.models.bug import BugDetectionResult, BugFinding
from app.models.patch import ProposedPatch
from app.models.repository import RepositoryUnderstanding
from app.models.root_cause import RootCauseAnalysis
from app.models.validation import ValidationResult


def test_bug_finding_model():
    bug = BugFinding(
        title="Incorrect wallet balance",
        description="Wallet balance is not updated after payment",
        file_path="app/wallet.py",
        severity="high",
        evidence="Balance update is missing",
        expected_behavior="Balance should decrease after payment",
        actual_behavior="Balance remains unchanged",
    )

    assert bug.title == "Incorrect wallet balance"
    assert bug.severity == "high"


def test_root_cause_model():
    analysis = RootCauseAnalysis(
        bug_title="Incorrect wallet balance",
        root_cause="Balance update logic is missing",
        affected_components=["wallet"],
        technical_explanation="Payment handler does not update wallet balance",
    )

    assert analysis.affected_components == ["wallet"]


def test_proposed_patch_model():
    patch = ProposedPatch(
        bug_title="Incorrect wallet balance",
        file_path="app/wallet.py",
        explanation="Updates the wallet balance after payment",
        original_code="balance = wallet.balance",
        patched_code="balance = wallet.balance - amount",
        diff="- balance = wallet.balance\n+ balance = wallet.balance - amount",
    )

    assert patch.file_path == "app/wallet.py"


def test_validation_result_model():
    result = ValidationResult(
        bug_title="Incorrect wallet balance",
        passed=True,
        status="passed",
        tests_run=["test_wallet_payment"],
        tests_passed=1,
        tests_failed=0,
        summary="All tests passed",
    )

    assert result.passed is True
    assert result.status == "passed"
    assert result.tests_passed == 1


def test_bug_finding_rejects_missing_required_fields():
    with pytest.raises(ValidationError):
        BugFinding(title="Incomplete bug finding")

def test_repository_understanding_model():
    repository = RepositoryUnderstanding(
        project_summary="A payment processing service",
        primary_language="Python",
        languages=["Python", "SQL"],
        frameworks=["FastAPI"],
        architecture="Modular backend application",
        entry_points=["app/main.py"],
        important_modules=["app/payments"],
        test_files=["tests/test_payments.py"],
        test_commands=["python -m pytest"],
        investigation_areas=["Payment processing", "Wallet balance updates"],
    )

    assert repository.primary_language == "Python"
    assert repository.frameworks == ["FastAPI"]
    assert repository.test_commands == ["python -m pytest"]

def test_bug_detection_result_model():
    result = BugDetectionResult(
        bugs=[
            BugFinding(
                title="Incorrect wallet balance",
                description="Balance is not updated after payment",
                file_path="app/wallet.py",
                severity="high",
                evidence="Balance update is missing",
                expected_behavior="Balance should decrease",
                actual_behavior="Balance remains unchanged",
            )
        ],
        analysis_summary="Found one functional bug",
    )

    assert len(result.bugs) == 1
    assert result.analysis_summary == "Found one functional bug"


def test_bug_detection_result_allows_no_bugs():
    result = BugDetectionResult(
        bugs=[],
        analysis_summary="No functional bugs identified",
    )

    assert result.bugs == []


def test_bug_finding_rejects_invalid_severity():
    with pytest.raises(ValidationError):
        BugFinding(
            title="Invalid severity",
            description="Test bug",
            file_path="app/example.py",
            severity="urgent",
            evidence="Test evidence",
            expected_behavior="Expected behavior",
            actual_behavior="Actual behavior",
        )