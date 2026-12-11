from typing import Literal

from pydantic import BaseModel, Field


class ValidationResult(BaseModel):
    bug_title: str = Field(
        description="Title of the bug being validated",
    )
    passed: bool = Field(
        description="Whether the patch passed validation",
    )
    status: Literal["passed", "failed", "not_run"] = Field(
        description="Overall patch validation status",
    )
    tests_run: list[str] = Field(
        default_factory=list,
        description="Tests executed during validation",
    )
    tests_passed: int = Field(
        default=0,
        ge=0,
        description="Number of tests that passed",
    )
    tests_failed: int = Field(
        default=0,
        ge=0,
        description="Number of tests that failed",
    )
    failure_details: list[str] = Field(
        default_factory=list,
        description="Details of any failed tests",
    )
    summary: str = Field(
        description="Summary of the validation outcome",
    )