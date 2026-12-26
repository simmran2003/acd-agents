
import json

from app.llm.base import LLMProvider
from app.models.bug import BugDetectionResult
from app.models.repository import RepositoryUnderstanding
from app.repository.inspector import discover_files, read_file_contents

SYSTEM_PROMPT = """
You are a senior software engineer specializing in functional bug detection.

Your task is to identify genuine functional bugs in the provided repository.

A functional bug is incorrect software behavior, such as:
- Incorrect business logic or calculations.
- Incorrect state updates.
- Missing handling of valid edge cases.
- Incorrect data transformations.
- Broken interactions between application components.
- Behavior that contradicts the intended requirements.
- Missing or incorrect validation that causes functional errors.

Important restrictions:
- Do NOT report security vulnerabilities as functional bugs.
- Do NOT report SQL injection, authentication vulnerabilities, or other security issues.
- Do NOT report code style issues, refactoring suggestions, or performance improvements as bugs.
- Do NOT assume that missing functionality is a bug without supporting evidence.
- Do NOT invent expected behavior or implementation details.
- Do NOT report speculative issues without concrete code or test evidence.
- Use the repository understanding and available source files to establish context.
- Consider existing tests and their assertions when evaluating behavior.
- If no genuine functional bugs can be established, return an empty bugs list.

For every bug, provide:
- A concise title.
- A detailed explanation of the incorrect behavior.
- The affected file path.
- An approximate line number when identifiable.
- A severity: critical, high, medium, or low.
- Concrete code or test evidence.
- The expected behavior.
- The actual behavior.

Only report bugs supported by the provided repository context.
"""


class BugDetectionAgent:

    def __init__(self, llm_provider: LLMProvider) -> None:
        self.llm_provider = llm_provider

    async def detect(
        self,
        repository_path: str,
        repository_understanding: RepositoryUnderstanding,
    ) -> BugDetectionResult:

        file_paths = discover_files(repository_path)

        important_modules = repository_understanding.important_modules
        entry_points = repository_understanding.entry_points
        test_files = repository_understanding.test_files

        def priority(path):
            file_name = path.as_posix()

            if file_name in entry_points:
                return 0

            if any(
                file_name == module or file_name.startswith(module.rstrip("/") + "/")
                for module in important_modules
            ):
                return 1

            if file_name in test_files:
                return 2

            return 3

        prioritized_files = sorted(file_paths, key=priority)

        selected_files = prioritized_files[:10]

        file_contents = read_file_contents(
            repository_path,
            selected_files,
        )

        remaining_characters = 20_000
        source_context = {}

        for index, (file_name, content) in enumerate(file_contents.items()):
            if remaining_characters <= 0:
                break

            remaining_files = len(file_contents) - index
            file_budget = min(
                4_000,
                max(1, remaining_characters // remaining_files),
            )
            selected_content = content[:file_budget]

            source_context[file_name] = selected_content
            remaining_characters -= len(selected_content)

        understanding_context = {
            "project_summary": repository_understanding.project_summary[:1_000],
            "primary_language": repository_understanding.primary_language,
            "languages": repository_understanding.languages[:20],
            "frameworks": repository_understanding.frameworks[:20],
            "architecture": repository_understanding.architecture[:1_000],
            "entry_points": repository_understanding.entry_points[:20],
            "important_modules": repository_understanding.important_modules[:30],
            "test_files": repository_understanding.test_files[:20],
            "test_file_count": len(repository_understanding.test_files),
            "test_commands": repository_understanding.test_commands[:10],
            "investigation_areas": (
                repository_understanding.investigation_areas[:10]
            ),
        }

        user_prompt = json.dumps(
            {
                "repository_understanding": understanding_context,
                "source_files": source_context,
            },
            separators=(",", ":"),
        )

        result = await self.llm_provider.generate_structured_output(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt,
            response_model=BugDetectionResult,
            operation="bug_detection",
        )

        if result is None:
            raise ValueError(
                "The LLM did not return a bug detection result"
            )

        return result
