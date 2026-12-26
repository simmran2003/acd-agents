
from difflib import unified_diff
from pathlib import Path

from app.llm.base import LLMProvider
from app.models.bug import BugFinding
from app.models.patch import PatchChange, ProposedPatch
from app.models.root_cause import RootCauseAnalysis
from app.repository.inspector import read_file_contents
from app.repository.source_context import select_source_excerpt

MAX_PATCH_CONTEXT_CHARACTERS = 8_000


class PatchGenerationAgent:
    def __init__(self, llm_provider: LLMProvider) -> None:
        self.llm_provider = llm_provider

    async def generate(
        self,
        repository_path: str,
        bug: BugFinding,
        root_cause: RootCauseAnalysis,
    ) -> ProposedPatch:
        file_path = Path(bug.file_path)

        if file_path.is_absolute() or ".." in file_path.parts:
            raise ValueError("Invalid repository file path")

        source_files = read_file_contents(repository_path, [file_path])

        if not source_files:
            raise FileNotFoundError(
                f"Could not read affected file: {bug.file_path}"
            )

        original_code = source_files[bug.file_path]

        if not original_code.strip():
            raise ValueError("Affected source file is empty")

        excerpt, excerpt_start_line = select_source_excerpt(
            original_code,
            bug.line_number,
            max_characters=MAX_PATCH_CONTEXT_CHARACTERS,
        )

        system_prompt = """
You are a senior software engineer specializing in fixing functional bugs.

Generate a minimal, evidence-based code patch for the supplied bug.

Rules:
- Fix only the identified functional bug.
- Do not report or fix security vulnerabilities.
- Do not perform unrelated refactoring or formatting changes.
- Preserve existing behavior wherever possible.
- Use the root-cause analysis to understand why the bug occurs.
- Modify only the supplied affected file.
- Do not invent APIs, functions, dependencies, or project behavior.
- Return only the smallest unique exact original code block to replace.
- Return only its replacement in patched_code, not the complete file.
- Do not execute code, tests, shell commands, or repository scripts.
- If the available evidence is insufficient for a reliable patch,
  do not invent a fix. Explain the uncertainty.
"""

        user_prompt = f"""
Bug: {bug.model_dump_json()}
Root cause: {root_cause.model_dump_json()}
Affected file: {bug.file_path}
Source excerpt starts at line {excerpt_start_line}:
{excerpt}
"""

        change = await self.llm_provider.generate_structured_output(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_model=PatchChange,
            operation="patch_generation",
        )

        if change is None:
            raise ValueError("LLM did not return a patch change")

        if not change.original_code.strip() or not change.patched_code.strip():
            raise ValueError("Generated patch change must not be empty")

        if change.original_code == change.patched_code:
            raise ValueError("Generated patch does not change the source")

        if original_code.count(change.original_code) != 1:
            raise ValueError(
                "Generated original code must match exactly once "
                "in the affected file"
            )

        diff = "".join(
            unified_diff(
                change.original_code.splitlines(keepends=True),
                change.patched_code.splitlines(keepends=True),
                fromfile=f"a/{bug.file_path}",
                tofile=f"b/{bug.file_path}",
            )
        )

        return ProposedPatch(
            bug_title=bug.title,
            file_path=bug.file_path,
            explanation=change.explanation,
            original_code=change.original_code,
            patched_code=change.patched_code,
            diff=diff,
        )
