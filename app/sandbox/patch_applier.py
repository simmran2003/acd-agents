
from pathlib import Path

from app.models.patch import ProposedPatch


class SandboxPatchApplier:
    def apply(
        self,
        workspace_path: str,
        patch: ProposedPatch,
    ) -> None:
        workspace_root = Path(workspace_path).resolve()
        relative_path = Path(patch.file_path)

        if relative_path.is_absolute() or ".." in relative_path.parts:
            raise ValueError("Patch contains an invalid file path")

        target_file = workspace_root / relative_path

        if not target_file.resolve().is_relative_to(workspace_root):
            raise ValueError("Patch target escapes the workspace")

        if target_file.is_symlink() or not target_file.is_file():
            raise ValueError("Patch target is not a regular file")

        original_content = target_file.read_text(encoding="utf-8")

        occurrences = original_content.count(patch.original_code)

        if occurrences != 1:
            raise ValueError(
                "Original code must match exactly once in the repository file"
            )

        patched_content = original_content.replace(
            patch.original_code,
            patch.patched_code,
            1,
        )

        target_file.write_text(
            patched_content,
            encoding="utf-8",
        )
