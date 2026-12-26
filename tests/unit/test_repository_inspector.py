from pathlib import Path

import pytest

from app.repository.inspector import (
    build_repository_summary,
    detect_entry_points,
    detect_frameworks,
    detect_language,
    detect_languages,
    detect_primary_language,
    detect_test_commands,
    discover_files,
    discover_test_files,
    read_file_contents,
)


def test_discover_files_excludes_unwanted_files(tmp_path: Path):
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "main.py").write_text("print('hello')")

    (tmp_path / ".venv").mkdir()
    (tmp_path / ".venv" / "package.py").write_text("ignored")

    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "package.js").write_text("ignored")

    (tmp_path / ".env").write_text("SECRET=value")
    (tmp_path / "private.pem").write_text("private key")
    (tmp_path / "credentials").write_text("cloud credentials")
    (tmp_path / "database.p12").write_text("private certificate")

    (tmp_path / ".aws").mkdir()
    (tmp_path / ".aws" / "credentials").write_text("cloud credentials")

    discovered = discover_files(str(tmp_path))

    assert Path("app/main.py") in discovered
    assert Path(".env") not in discovered
    assert Path("private.pem") not in discovered
    assert Path("credentials") not in discovered
    assert Path("database.p12") not in discovered
    assert Path(".aws/credentials") not in discovered
    assert Path(".venv/package.py") not in discovered
    assert Path("node_modules/package.js") not in discovered

def test_discover_files_respects_gitignore(tmp_path: Path):
    (tmp_path / ".gitignore").write_text(
        "*.log\n"
        "generated/\n"
        "secrets.json\n"
    )

    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "main.py").write_text("print('hello')")

    (tmp_path / "debug.log").write_text("debug output")
    (tmp_path / "secrets.json").write_text('{"secret": "value"}')

    (tmp_path / "generated").mkdir()
    (tmp_path / "generated" / "output.py").write_text("generated")
    (tmp_path / "generated" / "nested").mkdir()
    (tmp_path / "generated" / "nested" / "more.py").write_text("ignored")

    discovered = discover_files(str(tmp_path))

    assert Path("app/main.py") in discovered
    assert Path("debug.log") not in discovered
    assert Path("secrets.json") not in discovered
    assert Path("generated/output.py") not in discovered
    assert Path("generated/nested/more.py") not in discovered


def test_discover_files_does_not_follow_symlinks(tmp_path: Path):
    target = tmp_path / "target"
    target.mkdir()
    (target / "secret.py").write_text("secret")

    link = tmp_path / "linked"
    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError:
        pytest.skip("Symlink creation is not available")

    assert Path("linked/secret.py") not in discover_files(str(tmp_path))


def test_discover_files_excludes_large_files(tmp_path: Path):
    large_file = tmp_path / "large.py"
    large_file.write_text("x" * 100_001)

    discovered = discover_files(str(tmp_path))

    assert Path("large.py") not in discovered


def test_discover_files_rejects_invalid_directory(tmp_path: Path):
    invalid_path = tmp_path / "missing"

    with pytest.raises(ValueError):
        discover_files(str(invalid_path))

def test_read_file_contents_reads_source_files(tmp_path: Path):
    source_file = tmp_path / "app" / "main.py"
    source_file.parent.mkdir()
    source_file.write_text("print('hello')", encoding="utf-8")

    contents = read_file_contents(
        str(tmp_path),
        [Path("app/main.py")],
    )

    assert contents == {"app/main.py": "print('hello')"}


def test_read_file_contents_skips_binary_files(tmp_path: Path):
    binary_file = tmp_path / "image.png"
    binary_file.write_bytes(b"\x89PNG\r\n\x1a\n")

    contents = read_file_contents(
        str(tmp_path),
        [Path("image.png")],
    )

    assert contents == {}


def test_read_file_contents_rejects_paths_outside_repository(
    tmp_path: Path,
):
    repository = tmp_path / "repository"
    repository.mkdir()

    outside_file = tmp_path / "outside.py"
    outside_file.write_text("secret", encoding="utf-8")

    contents = read_file_contents(
        str(repository),
        [Path("../outside.py")],
    )

    assert contents == {}


def test_read_file_contents_skips_ignored_and_sensitive_files(tmp_path: Path):
    (tmp_path / ".gitignore").write_text("private/\n")
    (tmp_path / "private").mkdir()
    (tmp_path / "private" / "notes.py").write_text("ignored")
    (tmp_path / "credentials").write_text("secret")

    contents = read_file_contents(
        str(tmp_path),
        [Path("private/notes.py"), Path("credentials")],
    )

    assert contents == {}

def test_detect_languages_identifies_multiple_languages():
    file_paths = [
        Path("app/main.py"),
        Path("src/User.java"),
        Path("frontend/App.tsx"),
        Path("frontend/index.js"),
        Path("README.md"),
    ]

    languages = detect_languages(file_paths)

    assert languages == ["Java", "JavaScript", "Python", "TypeScript"]


def test_detect_languages_handles_uppercase_extensions():
    file_paths = [
        Path("app/MAIN.PY"),
        Path("src/USER.JAVA"),
    ]

    languages = detect_languages(file_paths)

    assert languages == ["Java", "Python"]


def test_detect_languages_returns_empty_list_for_unsupported_files():
    file_paths = [
        Path("README.md"),
        Path("LICENSE"),
        Path("config.yaml"),
    ]

    languages = detect_languages(file_paths)

    assert languages == []

def test_detect_primary_language_returns_most_common_language():
    file_paths = [
        Path("app/main.py"),
        Path("app/service.py"),
        Path("app/models.py"),
        Path("app/config.py"),
        Path("frontend/App.tsx"),
        Path("frontend/index.ts"),
        Path("frontend/utils.js"),
        Path("README.md"),
    ]

    assert detect_primary_language(file_paths) == "Python"


def test_detect_primary_language_handles_tied_counts():
    file_paths = [
        Path("app/main.py"),
        Path("frontend/App.tsx"),
    ]

    assert detect_primary_language(file_paths) in ["Python", "TypeScript"]


def test_detect_primary_language_returns_none_without_supported_languages():
    file_paths = [
        Path("README.md"),
        Path("config.yaml"),
    ]

    assert detect_primary_language(file_paths) is None

def test_detect_frameworks_identifies_multiple_frameworks():
    file_contents = {
        "requirements.txt": "fastapi\npydantic\ndjango\n",
        "package.json": '{"dependencies": {"react": "^19.0.0", "next": "^15.0.0"}}',
    }

    frameworks = detect_frameworks(file_contents)

    assert frameworks == ["Django", "FastAPI", "Next.js", "React"]


def test_detect_frameworks_ignores_unrelated_files():
    file_contents = {
        "README.md": "This project uses React and FastAPI.",
        "app/main.py": "import fastapi",
        "config.yaml": "framework: django",
    }

    frameworks = detect_frameworks(file_contents)

    assert frameworks == []


def test_detect_frameworks_returns_empty_list_without_manifests():
    file_contents = {}

    frameworks = detect_frameworks(file_contents)

    assert frameworks == []

def test_detect_language_identifies_file_extension():
    assert detect_language(Path("app/main.py")) == "Python"
    assert detect_language(Path("src/index.ts")) == "TypeScript"
    assert detect_language(Path("server.js")) == "JavaScript"


def test_detect_language_returns_none_for_unknown_extension():
    assert detect_language(Path("README.md")) is None


def test_detect_entry_points_identifies_python_entry_points():
    file_paths = [
        Path("main.py"),
        Path("app.py"),
        Path("utils.py"),
        Path("src/__main__.py"),
    ]

    assert detect_entry_points(file_paths) == [
        "app.py",
        "main.py",
        "src/__main__.py",
    ]


def test_detect_entry_points_supports_multiple_languages():
    file_paths = [
        Path("main.py"),
        Path("server.js"),
        Path("index.ts"),
        Path("Main.java"),
        Path("main.go"),
        Path("README.md"),
    ]

    assert detect_entry_points(file_paths) == [
        "Main.java",
        "index.ts",
        "main.go",
        "main.py",
        "server.js",
    ]


def test_detect_entry_points_returns_empty_list_when_none_found():
    file_paths = [
        Path("utils.py"),
        Path("components/Button.tsx"),
        Path("README.md"),
    ]

    assert detect_entry_points(file_paths) == []

def test_discover_test_files_identifies_python_tests():
    file_paths = [
        Path("tests/test_main.py"),
        Path("app/main.py"),
        Path("tests/user_test.py"),
        Path("README.md"),
    ]

    assert discover_test_files(file_paths) == [
        "tests/test_main.py",
        "tests/user_test.py",
    ]


def test_discover_test_files_supports_multiple_languages():
    file_paths = [
        Path("tests/test_api.test.js"),
        Path("src/user.spec.ts"),
        Path("src/Button.test.tsx"),
        Path("src/UserTest.java"),
        Path("cmd/main_test.go"),
        Path("src/main.ts"),
    ]

    assert discover_test_files(file_paths) == [
        "cmd/main_test.go",
        "src/Button.test.tsx",
        "src/UserTest.java",
        "src/user.spec.ts",
        "tests/test_api.test.js",
    ]


def test_discover_test_files_ignores_non_test_files():
    file_paths = [
        Path("app/main.py"),
        Path("src/index.ts"),
        Path("server.js"),
        Path("README.md"),
    ]

    assert discover_test_files(file_paths) == []


def test_discover_test_files_returns_sorted_paths():
    file_paths = [
        Path("tests/test_z.py"),
        Path("tests/test_a.py"),
        Path("tests/test_m.py"),
    ]

    assert discover_test_files(file_paths) == [
        "tests/test_a.py",
        "tests/test_m.py",
        "tests/test_z.py",
    ]

def test_detect_test_commands_identifies_python_test_configuration():
    file_contents = {
        "pyproject.toml": "[tool.pytest.ini_options]\ntestpaths = ['tests']",
        "pytest.ini": "[pytest]\ntestpaths = tests",
    }

    assert detect_test_commands(file_contents) == ["pytest"]


def test_detect_test_commands_identifies_javascript_test_script():
    file_contents = {
        "package.json": """
        {
            "scripts": {
                "test": "vitest run",
                "build": "vite build"
            }
        }
        """
    }

    assert detect_test_commands(file_contents) == ["npm test"]


def test_detect_test_commands_identifies_java_and_go():
    file_contents = {
        "pom.xml": "<project></project>",
        "build.gradle": "plugins {}",
        "go.mod": "module example.com/project",
    }

    assert detect_test_commands(file_contents) == [
        "./gradlew test",
        "go test ./...",
        "mvn test",
    ]


def test_detect_test_commands_returns_empty_list_without_configuration():
    file_contents = {
        "README.md": "Run tests using your preferred framework.",
        "app/main.py": "print('hello')",
    }

    assert detect_test_commands(file_contents) == []

def test_detect_test_commands_ignores_unrelated_package_scripts():
    file_contents = {
        "package.json": """
        {
            "scripts": {
                "build": "vite build",
                "lint": "eslint ."
            }
        }
        """
    }

    assert detect_test_commands(file_contents) == []


def test_detect_test_commands_handles_invalid_package_json():
    file_contents = {
        "package.json": "{ invalid json"
    }

    assert detect_test_commands(file_contents) == []

def test_build_repository_summary_extracts_repository_metadata(tmp_path):
    (tmp_path / "main.py").write_text("print('hello')")
    (tmp_path / "test_main.py").write_text("def test_main(): pass")
    (tmp_path / "requirements.txt").write_text("fastapi\npytest\n")

    summary = build_repository_summary(str(tmp_path))

    assert summary["primary_language"] == "Python"
    assert summary["languages"] == ["Python"]
    assert summary["frameworks"] == ["FastAPI"]
    assert summary["entry_points"] == ["main.py"]
    assert summary["test_files"] == ["test_main.py"]
    assert summary["test_commands"] == ["pytest"]


def test_build_repository_summary_returns_empty_metadata_for_empty_repository(
    tmp_path,
):
    summary = build_repository_summary(str(tmp_path))

    assert summary["primary_language"] is None
    assert summary["languages"] == []
    assert summary["frameworks"] == []
    assert summary["entry_points"] == []
    assert summary["test_files"] == []
    assert summary["test_commands"] == []