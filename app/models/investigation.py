from typing import Literal, TypedDict

from app.models.bug import BugFinding
from app.models.patch import ProposedPatch
from app.models.repository import RepositoryUnderstanding
from app.models.root_cause import RootCauseAnalysis
from app.models.validation import ValidationResult


class InvestigationState(TypedDict):
    investigation_id: str
    repository_url: str
    repository_path: str
    repository_name: str

    status: Literal[
        "pending",
        "in_progress",
        "completed",
        "completed_with_issues",
        "failed",
    ]

    current_stage: str
    repository_understanding: RepositoryUnderstanding | None
    bugs: list[BugFinding]
    root_cause_analysis: list[RootCauseAnalysis]
    proposed_patches: list[ProposedPatch]
    validation_results: list[ValidationResult]

    error: str | None