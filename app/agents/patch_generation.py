
from pathlib import Path

from app.llm.base import LLMProvider
from app.models.bug import BugFinding
from app.models.patch import ProposedPatch
from app.models.repository import RepositoryUnderstanding
from app.models.root_cause import RootCauseAnalysis
from app.repository.inspector import read_file_contents


class PatchGenerationAgent:
    def __init__(self, llm_provider: LLMProvider) -> None:
        self.llm_provider = llm_provider

    async def generate(
        self,
        repository_path: str,
        bug: BugFinding,
        root_cause: RootCauseAnalysis,
        repository_understanding: RepositoryUnderstanding,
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
- Return the complete original file content in original_code.
- Return the complete corrected file content in patched_code.
- Generate a valid unified diff in diff.
- Do not execute code, tests, shell commands, or repository scripts.
- If the available evidence is insufficient for a reliable patch,
  do not invent a fix. Explain the uncertainty.
"""

        user_prompt = f"""
Repository summary:
{repository_understanding.project_summary}

Bug:
{bug.model_dump_json(indent=2)}

Root cause:
{root_cause.model_dump_json(indent=2)}

Affected file:
{bug.file_path}

Original source code:
{original_code}

Generate a proposed patch using the required structured output.
"""

        patch = await self.llm_provider.generate_structured_output(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            output_model=ProposedPatch,
        )

        if patch is None:
            raise ValueError("LLM did not return a proposed patch")

        if patch.file_path != bug.file_path:
            raise ValueError("Generated patch targets an unexpected file")

        if patch.bug_title != bug.title:
            raise ValueError("Generated patch references an unexpected bug")

        return patch
