
import json
from pathlib import Path

from app.llm.base import LLMProvider
from app.models.repository import RepositoryUnderstanding
from app.repository.inspector import (
    build_repository_summary,
    discover_files,
    read_file_contents,
)


SYSTEM_PROMPT = """
You are a senior software engineer analyzing a software repository.

Your task is to understand the repository's purpose, architecture,
important modules, entry points, technologies, and testing setup.

Rules:
1. Base your analysis only on the supplied repository metadata and files.
2. Do not invent functionality, technologies, modules, or test commands.
3. Preserve the supplied deterministic metadata wherever possible.
4. If information cannot be established, clearly state that it is unknown.
5. Identify areas that deserve deeper investigation for functional bugs.
6. Focus on incorrect behavior, business logic errors, and edge cases.
7. Do not perform security vulnerability scanning.

Return the result using the supplied structured response schema.
"""


class RepositoryUnderstandingAgent:
    def __init__(self, llm_provider: LLMProvider) -> None:
        self.llm_provider = llm_provider

    async def understand(
        self,
        repository_path: str,
    ) -> RepositoryUnderstanding:
        repository_summary = build_repository_summary(repository_path)

        file_paths = discover_files(repository_path)

        prioritized_files = sorted(
            file_paths,
            key=lambda path: (
                0 if path.name.lower().startswith("readme") else
                1 if path.name in {
                    "package.json",
                    "requirements.txt",
                    "pyproject.toml",
                    "pom.xml",
                    "go.mod",
                    "Cargo.toml",
                } else
                2 if path.as_posix() in repository_summary["entry_points"] else
                3
            ),
        )

        selected_files = prioritized_files[:12]

        file_contents = read_file_contents(
            repository_path,
            selected_files,
        )

        remaining_characters = 40_000
        source_context = {}

        for file_name, content in file_contents.items():
            if remaining_characters <= 0:
                break

            selected_content = content[:remaining_characters]
            source_context[file_name] = selected_content
            remaining_characters -= len(selected_content)

        user_prompt = json.dumps(
            {
                "repository_metadata": repository_summary,
                "source_files": source_context,
            },
            indent=2,
        )

        result = await self.llm_provider.generate_structured_output(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt,
            response_model=RepositoryUnderstanding,
        )

        if result is None:
            raise ValueError(
                "The LLM did not return a repository understanding result"
            )

        return result
