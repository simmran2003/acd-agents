
from unittest.mock import AsyncMock, call

import pytest

from app.models.bug import BugDetectionResult, BugFinding
from app.models.investigation import InvestigationState
from app.models.patch import ProposedPatch
from app.models.repository import RepositoryUnderstanding
from app.models.root_cause import RootCauseAnalysis
from app.models.validation import ValidationResult
from app.orchestrator.investigation_graph import build_investigation_graph


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("second_patch_passed", "expected_status"),
    [
        (False, "completed_with_issues"),
        (True, "completed"),
    ],
)
async def test_investigation_workflow_completes(
    tmp_path,
    second_patch_passed,
    expected_status,
):
    repository_understanding = RepositoryUnderstanding(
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

    bug_findings = [
        BugFinding(
            title="Incorrect wallet balance",
            description="Wallet balance is not updated after payment",
            file_path="app/wallet.py",
            severity="high",
            evidence="Balance update is missing",
            expected_behavior="Balance should decrease after payment",
            actual_behavior="Balance remains unchanged",
        ),
        BugFinding(
            title="Incorrect payment status",
            description="Payment status remains pending after successful payment",
            file_path="app/payment.py",
            severity="medium",
            evidence="Status is not updated after successful processing",
            expected_behavior="Payment status should become completed",
            actual_behavior="Payment status remains pending",
        ),
    ]

    root_cause_results = [
        RootCauseAnalysis(
            bug_title="Incorrect wallet balance",
            root_cause="The wallet balance is never updated",
            affected_components=["wallet"],
            technical_explanation="The payment function does not subtract the amount.",
        ),
        RootCauseAnalysis(
            bug_title="Incorrect payment status",
            root_cause="The payment handler does not update the status",
            affected_components=["payment"],
            technical_explanation="The successful payment path skips the status update.",
        ),
    ]

    proposed_patches = [
        ProposedPatch(
            bug_title="Incorrect wallet balance",
            file_path="app/wallet.py",
            explanation="Subtract the payment amount from the balance",
            original_code="return balance",
            patched_code="return balance - amount",
            diff="- return balance\n+ return balance - amount",
        ),
        ProposedPatch(
            bug_title="Incorrect payment status",
            file_path="app/payment.py",
            explanation="Update the payment status after successful processing",
            original_code="return payment",
            patched_code='payment.status = "completed"\nreturn payment',
            diff='- return payment\n+ payment.status = "completed"\n+ return payment',
        ),
    ]

    repository_agent = AsyncMock()
    repository_agent.understand.return_value = repository_understanding

    bug_detection_agent = AsyncMock()
    bug_detection_agent.detect.return_value = BugDetectionResult(
        bugs=bug_findings,
        analysis_summary="Found two functional bugs",
    )

    root_cause_agent = AsyncMock()
    root_cause_agent.analyze.side_effect = root_cause_results

    patch_generation_agent = AsyncMock()
    patch_generation_agent.generate.side_effect = proposed_patches

    validation_results = [
        ValidationResult(
            status="not_run",
            bug_title="Incorrect wallet balance",
            passed=True,
            tests_run=[],
            tests_passed=0,
            tests_failed=0,
            failure_details=[],
            summary="Patch integrity checks passed.",
        ),
        ValidationResult(
            bug_title="Incorrect payment status",
            passed=second_patch_passed,
            status="failed",
            tests_run=[],
            tests_passed=0,
            tests_failed=0,
            failure_details=["Patch target file does not exist or is a symbolic link"],
            summary="Patch integrity checks failed.",
        ),
    ]

    patch_validation_agent = AsyncMock()
    patch_validation_agent.validate.side_effect = validation_results
    graph = build_investigation_graph(
        repository_understanding_agent=repository_agent,
        bug_detection_agent=bug_detection_agent,
        root_cause_analysis_agent=root_cause_agent,
        patch_generation_agent=patch_generation_agent,
        patch_validation_agent=patch_validation_agent,
    )

    initial_state: InvestigationState = {
        "investigation_id": "test-001",
        "repository_url": "https://github.com/example/payment-service",
        "repository_path": str(tmp_path),
        "repository_name": "payment-service",
        "status": "pending",
        "current_stage": "pending",
        "repository_understanding": None,
        "bugs": [],
        "root_cause_analysis": [],
        "proposed_patches": [],
        "validation_results": [],
        "error": None,
    }

    result = await graph.ainvoke(initial_state)

    assert result["status"] == expected_status
    assert result["current_stage"] == "completed"
    assert result["investigation_id"] == "test-001"
    assert result["repository_understanding"] == repository_understanding
    assert result["bugs"] == bug_findings
    assert result["root_cause_analysis"] == root_cause_results
    assert result["proposed_patches"] == proposed_patches

    repository_agent.understand.assert_awaited_once_with(str(tmp_path))

    bug_detection_agent.detect.assert_awaited_once_with(
        repository_path=str(tmp_path),
        repository_understanding=repository_understanding,
    )

    assert root_cause_agent.analyze.await_args_list == [
        call(
            repository_path=str(tmp_path),
            bug=bug,
            repository_understanding=repository_understanding,
        )
        for bug in bug_findings
    ]

    assert patch_generation_agent.generate.await_args_list == [
        call(
            repository_path=str(tmp_path),
            bug=bug,
            root_cause=root_cause,
            repository_understanding=repository_understanding,
        )
        for bug, root_cause in zip(
            bug_findings,
            root_cause_results,
            strict=True,
        )
    ]
    
    assert result["validation_results"] == validation_results

    assert patch_validation_agent.validate.await_args_list == [
        call(
            repository_path=str(tmp_path),
            bug=bug,
            patch=patch,
            test_commands=repository_understanding.test_commands,
        )
        for bug, patch in zip(
            bug_findings,
            proposed_patches,
            strict=True,
        )
    ]
