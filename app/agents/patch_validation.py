import asyncio
from pathlib import Path

from app.models.bug import BugFinding
from app.models.patch import ProposedPatch
from app.models.validation import ValidationResult
from app.sandbox.docker_runner import DockerSandboxRunner
from app.sandbox.patch_applier import SandboxPatchApplier
from app.sandbox.test_command import resolve_test_command
from app.sandbox.workspace import SandboxWorkspace


class PatchValidationAgent:
    async def validate(
        self,
        repository_path: str,
        bug: BugFinding,
        patch: ProposedPatch,
        test_commands: list[str] | None = None,
    ) -> ValidationResult:
        failures = []

        if patch.bug_title != bug.title:
            failures.append("Patch references a different bug")

        if patch.file_path != bug.file_path:
            failures.append("Patch targets an unexpected file")

        file_path = Path(bug.file_path)

        if file_path.is_absolute() or ".." in file_path.parts:
            failures.append("Patch contains an invalid repository file path")

        if not patch.original_code.strip():
            failures.append("Patch does not contain the original code")

        if not patch.patched_code.strip():
            failures.append(
                "Patch does not contain the proposed replacement code"
            )

        if patch.original_code == patch.patched_code:
            failures.append(
                "Original code and patched code are identical"
            )

        if not patch.diff.strip():
            failures.append("Patch does not contain a unified diff")

        repository_root = Path(repository_path).resolve()
        target_candidate = repository_root / file_path

        if target_candidate.is_symlink():
            failures.append("Patch target file is a symbolic link")
        else:
            target_file = target_candidate.resolve()

            if not target_file.is_relative_to(repository_root):
                failures.append(
                    "Patch target resolves outside the repository"
                )
            elif not target_file.is_file():
                failures.append("Patch target file does not exist")

        tests_run = []
        tests_passed = 0
        tests_failed = 0
        tests_not_run_reason = None

        if not failures and test_commands:
            command = resolve_test_command(test_commands)

            if command is None:
                tests_not_run_reason = (
                    "Detected test commands are not supported "
                    "by the sandbox."
                )
            else:
                workspace = None

                try:
                    workspace = SandboxWorkspace().create(repository_path)

                    workspace_repository = (
                        Path(workspace.name) / "repository"
                    )

                    SandboxPatchApplier().apply(
                        str(workspace_repository),
                        patch,
                    )

                    tests_run.append(" ".join(command))

                    result = await DockerSandboxRunner().run(
                        str(workspace_repository),
                        command,
                    )

                    if not result["passed"]:
                        tests_failed += 1

                        output = "\n".join(
                            part
                            for part in [
                                result["stdout"],
                                result["stderr"],
                            ]
                            if part
                        )

                        failures.append(
                            "Repository tests failed or sandbox execution "
                            "could not complete "
                            f"(exit code: {result['exit_code']}): "
                            f"{output or 'No output available.'}"
                        )
                    else:
                        tests_passed += 1

                except (OSError, asyncio.SubprocessError) as exc:
                    failures.append(
                        "Sandbox validation could not complete: "
                        f"{type(exc).__name__}"
                    )

                finally:
                    if workspace is not None:
                        workspace.cleanup()

        if failures:
            status = "failed"
        elif tests_run:
            status = "passed"
        else:
            status = "not_run"

        failure_details = list(failures)
        if tests_not_run_reason is not None:
            failure_details.append(tests_not_run_reason)

        if status == "passed":
            summary = "Patch integrity checks and repository tests passed."
        elif status == "not_run":
            summary = (
                "Patch integrity checks passed. "
                "Repository tests have not been executed."
            )
            if tests_not_run_reason is not None:
                summary = f"{summary} {tests_not_run_reason}"
        else:
            summary = "Patch validation failed."

        return ValidationResult(
            bug_title=bug.title,
            passed=status == "passed",
            status=status,
            tests_run=tests_run,
            tests_passed=tests_passed,
            tests_failed=tests_failed,
            failure_details=failure_details,
            summary=summary,
        )