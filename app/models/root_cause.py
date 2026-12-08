from pydantic import BaseModel, Field


class RootCauseAnalysis(BaseModel):
    bug_title: str = Field(
        description="Title of the bug being investigated",
    )
    root_cause: str = Field(
        description="Underlying reason the bug occurs",
    )
    affected_components: list[str] = Field(
        description="Components or modules affected by the bug",
    )
    technical_explanation: str = Field(
        description="Technical explanation of the faulty implementation",
    )
    contributing_factors: list[str] = Field(
        default_factory=list,
        description="Additional factors that contribute to the bug",
    )