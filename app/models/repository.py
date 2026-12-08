from pydantic import BaseModel, Field


class RepositoryUnderstanding(BaseModel):
    project_summary: str = Field(
        description="Summary of the repository's purpose and functionality",
    )
    primary_language: str | None = Field(
        description="Main programming language used,if identifiable",
    )
    languages: list[str] = Field(
        description="Programming languages found in the repository",
    )
    frameworks: list[str] = Field(
        description="Frameworks and major technologies identified",
    )
    architecture: str = Field(
        description="High-level explanation of the repository architecture",
    )
    entry_points: list[str] = Field(
        description="Important application entry points",
    )
    important_modules: list[str] = Field(
        description="Important modules and their responsibilities",
    )
    test_files: list[str] = Field(
        description="Existing test files identified",
    )
    test_commands: list[str] = Field(
        description="Commands used to execute the repository's tests",
    )
    investigation_areas: list[str] = Field(
        description="Areas that deserve deeper functional investigation",
    )