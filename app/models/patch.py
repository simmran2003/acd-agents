from pydantic import BaseModel, Field


class ProposedPatch(BaseModel):
    bug_title: str = Field(
        description="Title of the bug this patch addresses",
    )
    file_path: str = Field(
        description="Path of the file to be modified",
    )
    explanation: str = Field(
        description="Why this change fixes the identified bug",
    )
    original_code: str = Field(
        description="Original code that needs to be changed",
    )
    patched_code: str = Field(
        description="Proposed replacement code",
    )
    diff: str = Field(
        description="Unified diff representing the proposed change",
    )