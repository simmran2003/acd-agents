import json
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
    ".next",
    ".pytest_cache",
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

MAX_FILE_SIZE = 100_000

def load_gitignore_spec(root: Path) -> pathspec.PathSpec:
    gitignore_path = root / ".gitignore"

    if not gitignore_path.is_file():
        return pathspec.PathSpec.from_lines("gitwildmatch", [])

    try:
        lines = gitignore_path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return pathspec.PathSpec.from_lines("gitwildmatch", [])

    return pathspec.PathSpec.from_lines("gitwildmatch", lines)

def discover_files(repository_path: str) -> list[Path]:
    root = Path(repository_path).resolve()

    if not root.exists() or not root.is_dir():
        raise ValueError("Repository path must be an existing directory")

    gitignore_spec = load_gitignore_spec(root)
    discovered_files = []

    for file_path in root.rglob("*"):
        relative_path = file_path.relative_to(root)

        if gitignore_spec.match_file(relative_path.as_posix()):
            continue

        if any(
            part in EXCLUDED_DIRECTORIES
            for part in relative_path.parts
        ):
            continue
        if file_path.is_symlink() or not file_path.is_file():
            continue

        if (
            file_path.name in EXCLUDED_FILES
            or file_path.name.startswith(".env")
            or file_path.suffix.lower() in {".pem", ".key"}
        ):
            continue

        if file_path.suffix == ".pyc":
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

    for relative_path in file_paths:
        file_path = (root / relative_path).resolve()

        if not file_path.is_relative_to(root):
            continue

        if not file_path.is_file() or file_path.is_symlink():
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
) -> dict:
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
