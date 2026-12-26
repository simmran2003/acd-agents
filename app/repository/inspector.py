import json
import os
from pathlib import Path

import pathspec

EXCLUDED_DIRECTORIES = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    "dist",
    "build",
    "env",
    ".next",
    ".aws",
    ".ssh",
    ".kube",
    ".terraform",
    ".tox",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "coverage",
}

EXCLUDED_FILES = {
    ".env",
    ".env.local",
    ".env.production",
    "id_rsa",
    "id_ed25519",
}

EXCLUDED_FILE_PATTERNS = (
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

MAX_FILE_SIZE = 100_000


def _is_excluded_path(relative_path: Path) -> bool:
    if any(part.lower() in EXCLUDED_DIRECTORIES for part in relative_path.parts):
        return True

    name = relative_path.name.lower()
    return (
        name in EXCLUDED_FILES
        or name.startswith(".env")
        or any(Path(name).match(pattern) for pattern in EXCLUDED_FILE_PATTERNS)
    )


def _build_gitignore_spec(lines: list[str]) -> pathspec.PathSpec:
    gitignore_spec_type = getattr(pathspec, "GitIgnoreSpec", None)
    if gitignore_spec_type is not None:
        return gitignore_spec_type.from_lines(lines)

    return pathspec.PathSpec.from_lines("gitwildmatch", lines)


def load_gitignore_spec(root: Path) -> pathspec.PathSpec:
    gitignore_path = root / ".gitignore"

    if not gitignore_path.is_file():
        return _build_gitignore_spec([])

    try:
        lines = gitignore_path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return _build_gitignore_spec([])

    return _build_gitignore_spec(lines)

def discover_files(repository_path: str) -> list[Path]:
    root = Path(repository_path).resolve()

    if not root.exists() or not root.is_dir():
        raise ValueError("Repository path must be an existing directory")

    gitignore_spec = load_gitignore_spec(root)
    discovered_files = []

    for directory, directory_names, file_names in os.walk(
        root,
        topdown=True,
        followlinks=False,
    ):
        current_directory = Path(directory)
        relative_directory = current_directory.relative_to(root)
        retained_directories = []

        for directory_name in directory_names:
            directory_path = current_directory / directory_name
            relative_path = (relative_directory / directory_name).as_posix()

            if (
                directory_name.lower() in EXCLUDED_DIRECTORIES
                or directory_path.is_symlink()
                or gitignore_spec.match_file(relative_path)
                or gitignore_spec.match_file(f"{relative_path}/")
            ):
                continue

            retained_directories.append(directory_name)

        directory_names[:] = retained_directories

        for file_name in file_names:
            file_path = current_directory / file_name
            relative_path = file_path.relative_to(root)

            if (
                gitignore_spec.match_file(relative_path.as_posix())
                or file_path.is_symlink()
                or _is_excluded_path(relative_path)
                or file_path.suffix.lower() == ".pyc"
            ):
                continue

            try:
                if file_path.stat().st_size > MAX_FILE_SIZE:
                    continue
            except OSError:
                continue

            discovered_files.append(relative_path)

    return sorted(discovered_files)

def read_file_contents(
    repository_path: str,
    file_paths: list[Path],
) -> dict[str, str]:
    root = Path(repository_path).resolve()
    contents = {}
    gitignore_spec = load_gitignore_spec(root)

    for relative_path in file_paths:
        if (
            _is_excluded_path(relative_path)
            or gitignore_spec.match_file(relative_path.as_posix())
        ):
            continue

        candidate_path = root / relative_path

        if candidate_path.is_symlink():
            continue

        file_path = candidate_path.resolve()

        if not file_path.is_relative_to(root) or not file_path.is_file():
            continue

        try:
            if file_path.stat().st_size > MAX_FILE_SIZE:
                continue

            content = file_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue

        contents[relative_path.as_posix()] = content

    return contents

LANGUAGE_EXTENSIONS = {
    ".py": "Python",
    ".java": "Java",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".go": "Go",
    ".rs": "Rust",
    ".cpp": "C++",
    ".c": "C",
    ".cs": "C#",
    ".rb": "Ruby",
    ".php": "PHP",
    ".swift": "Swift",
    ".kt": "Kotlin",
    ".scala": "Scala",
    ".html": "HTML",
    ".css": "CSS",
    ".sql": "SQL",
}


def detect_languages(file_paths: list[Path]) -> list[str]:
    languages = {
        LANGUAGE_EXTENSIONS[file_path.suffix.lower()]
        for file_path in file_paths
        if file_path.suffix.lower() in LANGUAGE_EXTENSIONS
    }

    return sorted(languages)

def detect_primary_language(file_paths: list[Path]) -> str | None:
    language_counts = {}

    for file_path in file_paths:
        extension = file_path.suffix.lower()
        language = LANGUAGE_EXTENSIONS.get(extension)

        if language:
            language_counts[language] = language_counts.get(language, 0) + 1

    if not language_counts:
        return None

    return max(
        language_counts,
        key=language_counts.get,
    )

FRAMEWORK_MARKERS = {
    "FastAPI": ["fastapi"],
    "Django": ["django"],
    "Flask": ["flask"],
    "React": ["react"],
    "Next.js": ["next"],
    "Vue.js": ["vue"],
    "Angular": ["@angular/core"],
    "Express.js": ["express"],
    "Spring Boot": ["spring-boot"],
}


FRAMEWORK_MANIFESTS = {
    "requirements.txt",
    "pyproject.toml",
    "Pipfile",
    "package.json",
    "pom.xml",
    "build.gradle",
    "build.gradle.kts",
}


def detect_frameworks(file_contents: dict[str, str]) -> list[str]:
    manifest_contents = [
        content.lower()
        for file_path, content in file_contents.items()
        if Path(file_path).name in FRAMEWORK_MANIFESTS
    ]

    combined_content = "\n".join(manifest_contents)

    frameworks = [
        framework
        for framework, markers in FRAMEWORK_MARKERS.items()
        if any(marker in combined_content for marker in markers)
    ]

    return sorted(frameworks)

ENTRY_POINT_MARKERS = {
    "Python": [
        "main.py",
        "app.py",
        "manage.py",
        "__main__.py",
    ],
    "JavaScript": [
        "index.js",
        "server.js",
        "app.js",
    ],
    "TypeScript": [
        "index.ts",
        "server.ts",
        "app.ts",
    ],
    "Java": [
        "Application.java",
        "Main.java",
    ],
    "Go": [
        "main.go",
    ],
}

LANGUAGE_BY_EXTENSION = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".java": "Java",
    ".go": "Go",
}

def detect_language(file_path: Path) -> str | None:
    return LANGUAGE_BY_EXTENSION.get(file_path.suffix.lower())

def detect_entry_points(file_paths: list[Path]) -> list[str]:
    entry_points = []

    for file_path in file_paths:
        if file_path.name in ENTRY_POINT_MARKERS.get(
            detect_language(file_path), []
        ):
            entry_points.append(file_path.as_posix())

    return sorted(entry_points)

TEST_FILE_PATTERNS = {
    "Python": [
        "test_*.py",
        "*_test.py",
    ],
    "JavaScript": [
        "*.test.js",
        "*.spec.js",
    ],
    "TypeScript": [
        "*.test.ts",
        "*.spec.ts",
        "*.test.tsx",
        "*.spec.tsx",
    ],
    "Java": [
        "*Test.java",
        "*Tests.java",
    ],
    "Go": [
        "*_test.go",
    ],
}

def discover_test_files(file_paths: list[Path]) -> list[str]:
    test_files = []

    for file_path in file_paths:
        language = detect_language(file_path)

        patterns = TEST_FILE_PATTERNS.get(language, [])

        if any(file_path.match(pattern) for pattern in patterns):
            test_files.append(file_path.as_posix())

    return sorted(test_files)

TEST_COMMANDS = {
    "pytest": "pytest",
    "unittest": "python -m unittest",
    "npm": "npm test",
    "yarn": "yarn test",
    "pnpm": "pnpm test",
    "maven": "mvn test",
    "gradle": "./gradlew test",
    "go": "go test ./...",
}

def detect_test_commands(file_contents: dict[str, str]) -> list[str]:
    commands = []

    for file_path, content in file_contents.items():
        file_name = Path(file_path).name.lower()

        if file_name == "package.json":
            try:
                package_data = json.loads(content)
            except json.JSONDecodeError:
                continue

            scripts = package_data.get("scripts", {})

            if isinstance(scripts, dict) and scripts.get("test"):
                commands.append(TEST_COMMANDS["npm"])

        elif file_name == "pytest.ini":
            commands.append(TEST_COMMANDS["pytest"])

        elif file_name == "requirements.txt":
            if any(
                line.strip().lower().split("==")[0].split(">=")[0].split("<=")[0]
                == "pytest"
                for line in content.splitlines()
            ):
                commands.append(TEST_COMMANDS["pytest"])

        elif file_name == "pyproject.toml":
            if "[tool.pytest" in content.lower():
                commands.append(TEST_COMMANDS["pytest"])

        elif file_name == "pom.xml":
            commands.append(TEST_COMMANDS["maven"])

        elif file_name in {"build.gradle", "build.gradle.kts"}:
            commands.append(TEST_COMMANDS["gradle"])

        elif file_name == "go.mod":
            commands.append(TEST_COMMANDS["go"])

    return sorted(set(commands))

def build_repository_summary(
    repository_path: str,
    file_paths: list[Path] | None = None,
) -> dict:
    if file_paths is None:
        file_paths = discover_files(repository_path)

    metadata_file_names = {
        "requirements.txt",
        "pyproject.toml",
        "Pipfile",
        "package.json",
        "pom.xml",
        "build.gradle",
        "build.gradle.kts",
        "pytest.ini",
        "go.mod",
    }

    metadata_files = [
        file_path
        for file_path in file_paths
        if file_path.name in metadata_file_names
    ]

    file_contents = read_file_contents(
        repository_path,
        metadata_files,
    )

    languages = detect_languages(file_paths)
    primary_language = detect_primary_language(file_paths)
    frameworks = detect_frameworks(file_contents)
    entry_points = detect_entry_points(file_paths)
    test_files = discover_test_files(file_paths)
    test_commands = detect_test_commands(file_contents)

    return {
        "project_summary": "",
        "primary_language": primary_language,
        "languages": languages,
        "frameworks": frameworks,
        "architecture": "",
        "entry_points": entry_points,
        "important_modules": [],
        "test_files": test_files,
        "test_commands": test_commands,
        "investigation_areas": [],
    }
