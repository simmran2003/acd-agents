from typing import Literal

from pydantic import BaseModel, Field


class BugFinding(BaseModel):
    title: str = Field(description="Short description of the functional bug")
    description: str = Field(description="Detailed explanation of the incorrect behavior")
    file_path: str = Field(description="Path of the affected file")
    line_number: int | None = Field(
        default=None,
        description="Approximate line number where the bug occurs",
    )
    severity: Literal["critical", "high", "medium", "low"] = Field(
        description="Bug severity: critical, high, medium, or low",
    )
    evidence: str = Field(
        description="Code or test evidence supporting the finding",
    )
    expected_behavior: str = Field(description="What the software should do")
    actual_behavior: str = Field(description="What the software currently does")

class BugDetectionResult(BaseModel):
    bugs: list[BugFinding] = Field(
        description="Functional bugs identified in the repository",
    )
    analysis_summary: str = Field(
        description="Summary of the functional analysis performed",
    )