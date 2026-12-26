from pydantic import BaseModel, Field


class PatchChange(BaseModel):
    explanation: str = Field(
        description="Why this minimal change fixes the identified bug",
    )
    original_code: str = Field(
        description="Smallest unique exact code block to replace",
    )
    patched_code: str = Field(
        description="Replacement for original_code only, not the full file",
    )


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
        description="Smallest unique original code block that is replaced",
    )
    patched_code: str = Field(
        description="Replacement code block",
    )
    diff: str = Field(
        description="Unified diff representing the proposed change",
    )