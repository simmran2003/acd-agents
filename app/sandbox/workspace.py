
import shutil
import tempfile
from pathlib import Path


EXCLUDED_DIRECTORIES = {
    ".git",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    "node_modules",
    ".aws",
    ".ssh",
    ".kube",
    ".terraform",
    ".tox",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
}

EXCLUDED_PATTERNS = (
    ".env",
    ".env.*",
    "*.pem",
    "*.key",
    "*.p12",
    "*.pfx",
    "*.crt",
    "*.cer",
    "*.jks",
    "id_rsa*",
    "id_ed25519*",
    "*.tfstate",
    "*.tfstate.*",
    "credentials",
    "secrets.*",
)


def ignore_repository_files(
    directory: str,
    names: list[str],
) -> set[str]:
    current_directory = Path(directory)
    ignored = set()

    for name in names:
        path = current_directory / name

        if path.is_symlink():
            ignored.add(name)
        elif path.is_dir() and name in EXCLUDED_DIRECTORIES:
            ignored.add(name)
        elif any(path.match(pattern) for pattern in EXCLUDED_PATTERNS):
            ignored.add(name)

    return ignored


class SandboxWorkspace:
    def create(self, repository_path: str) -> tempfile.TemporaryDirectory:
        source = Path(repository_path).resolve()

        if not source.is_dir():
            raise ValueError("Repository path is not a directory")

        workspace = tempfile.TemporaryDirectory(
            prefix="acd-validation-",
        )

        destination = Path(workspace.name) / "repository"

        try:
            shutil.copytree(
                source,
                destination,
                ignore=ignore_repository_files,
                symlinks=True,
            )
        except Exception:
            workspace.cleanup()
            raise

        return workspace
