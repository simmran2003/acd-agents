
import json
from pathlib import Path

from app.llm.base import LLMProvider
from app.models.bug import BugFinding
from app.models.repository import RepositoryUnderstanding
from app.models.root_cause import RootCauseAnalysis
from app.repository.inspector import read_file_contents
from app.repository.source_context import select_source_excerpt

SYSTEM_PROMPT = """
You are a senior software engineer specializing in root cause analysis.

Your task is to investigate the underlying technical cause of a
confirmed functional bug in a software repository.

Analyze the provided bug finding, repository understanding, and
relevant source code.

Your responsibilities:
- Identify the actual underlying reason the bug occurs.
- Explain the faulty implementation or missing logic.
- Identify the affected components and modules.
- Identify additional contributing factors where supported by evidence.
- Distinguish the root cause from the visible symptoms of the bug.

Important restrictions:
- Do not simply repeat the bug description as the root cause.
- Do not invent implementation details or assumptions.
- Do not report security vulnerabilities.
- Do not propose code patches in this stage.
- Base your analysis on the supplied repository evidence.
- If evidence is insufficient, explicitly explain what remains uncertain.
- Do not claim that a contributing factor is confirmed without evidence.

Return a structured root cause analysis.
"""


class RootCauseAnalysisAgent:

    def __init__(self, llm_provider: LLMProvider) -> None:
        self.llm_provider = llm_provider

    async def analyze(
        self,
        repository_path: str,
        bug: BugFinding,
        repository_understanding: RepositoryUnderstanding,
    ) -> RootCauseAnalysis:

        file_contents = read_file_contents(
            repository_path,
            [Path(bug.file_path)],
        )

        source_context = {}

        for file_path, content in file_contents.items():
            excerpt, start_line = select_source_excerpt(
                content,
                bug.line_number,
                max_characters=8_000,
            )
            source_context[file_path] = {
                "starts_at_line": start_line,
                "content": excerpt,
            }

        bug_file = Path(bug.file_path).as_posix()
        relevant_modules = [
            module
            for module in repository_understanding.important_modules
            if (
                bug_file == module
                or bug_file.startswith(module.rstrip("/") + "/")
                or module.startswith(bug_file.rsplit("/", 1)[0] + "/")
            )
        ][:10]
        repository_context = {
            "primary_language": repository_understanding.primary_language,
            "frameworks": repository_understanding.frameworks[:10],
            "relevant_modules": relevant_modules,
        }

        user_prompt = json.dumps(
            {
                "bug_finding": bug.model_dump(),
                "repository_context": repository_context,
                "source_files": source_context,
            },
            separators=(",", ":"),
        )

        result = await self.llm_provider.generate_structured_output(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt,
            response_model=RootCauseAnalysis,
            operation="root_cause_analysis",
        )

        if result is None:
            raise ValueError(
                "The LLM did not return a root cause analysis result"
            )

        return result
