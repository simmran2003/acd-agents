import argparse
import asyncio
import json
import sys
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from app.agents.bug_detection import BugDetectionAgent
from app.agents.patch_generation import PatchGenerationAgent
from app.agents.repository_understanding import RepositoryUnderstandingAgent
from app.agents.root_cause_analysis import RootCauseAnalysisAgent
from app.core.config import get_settings
from app.llm.gemini_provider import GeminiProvider, TokenUsage
from app.models.bug import BugFinding
from app.models.repository import RepositoryUnderstanding
from app.models.root_cause import RootCauseAnalysis

SCHEMA_VERSION = 1
EXPECTED_OPERATIONS = (
    "repository_understanding",
    "bug_detection",
    "root_cause_analysis",
    "patch_generation",
)

SAMPLE_SOURCE = """def deduct_balance(balance: int, amount: int) -> int:
    return balance
"""

SAMPLE_BUG = BugFinding(
    title="Wallet balance is not reduced",
    description="The deduction function returns the original balance.",
    file_path="app/wallet.py",
    line_number=2,
    severity="high",
    evidence="The function returns balance without subtracting amount.",
    expected_behavior="Return the balance after subtracting the amount.",
    actual_behavior="Return the original balance unchanged.",
)

SAMPLE_ROOT_CAUSE = RootCauseAnalysis(
    bug_title=SAMPLE_BUG.title,
    root_cause="The function returns the current balance without deduction.",
    affected_components=["app.wallet.deduct_balance"],
    technical_explanation=(
        "The implementation does not use amount when calculating the result."
    ),
)

SAMPLE_UNDERSTANDING = RepositoryUnderstanding(
    project_summary="A small Python wallet application.",
    primary_language="Python",
    languages=["Python"],
    frameworks=[],
    architecture="A single module contains wallet balance operations.",
    entry_points=["app/wallet.py"],
    important_modules=["app/wallet.py"],
    test_files=["tests/test_wallet.py"],
    test_commands=["pytest"],
    investigation_areas=["Wallet balance updates"],
)


def _create_sample_repository(repository: Path) -> None:
    (repository / "app").mkdir()
    (repository / "tests").mkdir()
    (repository / "README.md").write_text(
        "# Sample wallet\nA minimal Python wallet project.\n",
        encoding="utf-8",
    )
    (repository / "requirements.txt").write_text("pytest\n", encoding="utf-8")
    (repository / "app" / "wallet.py").write_text(
        SAMPLE_SOURCE,
        encoding="utf-8",
    )
    (repository / "tests" / "test_wallet.py").write_text(
        "from app.wallet import deduct_balance\n\n"
        "def test_deduct_balance():\n"
        "    assert deduct_balance(10, 3) == 7\n",
        encoding="utf-8",
    )


async def _run_agent_requests(
    repository: Path,
    provider: GeminiProvider,
) -> None:
    understanding_agent = RepositoryUnderstandingAgent(provider)
    await understanding_agent.understand(str(repository))

    await BugDetectionAgent(provider).detect(
        repository_path=str(repository),
        repository_understanding=SAMPLE_UNDERSTANDING,
    )

    await RootCauseAnalysisAgent(provider).analyze(
        repository_path=str(repository),
        bug=SAMPLE_BUG,
        repository_understanding=SAMPLE_UNDERSTANDING,
    )

    await PatchGenerationAgent(provider).generate(
        repository_path=str(repository),
        bug=SAMPLE_BUG,
        root_cause=SAMPLE_ROOT_CAUSE,
    )


def _build_report(
    model: str,
    runs: int,
    calls: list[dict[str, Any]],
) -> dict[str, Any]:
    expected_call_count = runs * len(EXPECTED_OPERATIONS)
    if len(calls) != expected_call_count:
        raise ValueError(
            "Gemini did not report token usage for every benchmark request: "
            f"expected {expected_call_count}, got {len(calls)}"
        )

    by_operation: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for call in calls:
        if (
            call["input_tokens"] is None
            or call["output_tokens"] is None
            or call["total_tokens"] is None
        ):
            raise ValueError(
                "Gemini returned incomplete token usage metadata for "
                f"{call['operation']}"
            )
        by_operation[call["operation"]].append(call)

    operation_summary = {}
    for operation in EXPECTED_OPERATIONS:
        operation_calls = by_operation[operation]
        if len(operation_calls) != runs:
            raise ValueError(
                f"Expected {runs} usage records for {operation}, "
                f"got {len(operation_calls)}"
            )
        operation_summary[operation] = {
            metric: sum(call[metric] for call in operation_calls) / runs
            for metric in ("input_tokens", "output_tokens", "total_tokens")
        }

    return {
        "schema_version": SCHEMA_VERSION,
        "model": model,
        "runs": runs,
        "calls": calls,
        "average_tokens_per_run": {
            metric: sum(call[metric] for call in calls) / runs
            for metric in ("input_tokens", "output_tokens", "total_tokens")
        },
        "average_tokens_by_operation": operation_summary,
    }


def _load_report(path: Path) -> dict[str, Any]:
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not read benchmark report {path}: {exc}") from exc

    if report.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"Unsupported benchmark report schema in {path}")
    return report


def _format_delta(current: float, baseline: float) -> str:
    difference = current - baseline
    if baseline == 0:
        return f"{difference:+.1f} tokens"
    percentage = difference / baseline * 100
    return f"{difference:+.1f} tokens ({percentage:+.1f}%)"


def _print_report(
    report: dict[str, Any],
    baseline: dict[str, Any] | None = None,
) -> None:
    print(
        f"Gemini token benchmark | model={report['model']} "
        f"| runs={report['runs']}"
    )
    print(
        f"{'Operation':<26} {'Input avg':>12} {'Output avg':>12} "
        f"{'Total avg':>12}"
    )

    for operation, metrics in report["average_tokens_by_operation"].items():
        line = (
            f"{operation:<26} {metrics['input_tokens']:>12.1f} "
            f"{metrics['output_tokens']:>12.1f} "
            f"{metrics['total_tokens']:>12.1f}"
        )
        if baseline is not None:
            previous = baseline["average_tokens_by_operation"][operation]
            line += (
                " | total change "
                f"{_format_delta(metrics['total_tokens'], previous['total_tokens'])}"
            )
        print(line)

    totals = report["average_tokens_per_run"]
    line = (
        f"{'TOTAL / RUN':<26} {totals['input_tokens']:>12.1f} "
        f"{totals['output_tokens']:>12.1f} {totals['total_tokens']:>12.1f}"
    )
    if baseline is not None:
        previous_total = baseline["average_tokens_per_run"]["total_tokens"]
        line += (
            " | total change "
            f"{_format_delta(totals['total_tokens'], previous_total)}"
        )
    print(line)


async def run_benchmark(runs: int) -> dict[str, Any]:
    if runs < 1:
        raise ValueError("runs must be at least 1")

    settings = get_settings()
    calls: list[dict[str, Any]] = []
    current_run = 0

    def record_usage(usage: TokenUsage) -> None:
        calls.append({"run": current_run, **asdict(usage)})

    provider = GeminiProvider(usage_callback=record_usage)

    with TemporaryDirectory(prefix="acd-token-benchmark-") as temporary_dir:
        repository = Path(temporary_dir)
        _create_sample_repository(repository)

        for current_run in range(1, runs + 1):
            await _run_agent_requests(repository, provider)

    return _build_report(settings.gemini_model, runs, calls)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Measure actual Gemini token usage for the repository's "
            "four LLM-backed investigation stages."
        )
    )
    parser.add_argument(
        "--runs",
        type=int,
        default=1,
        help="Number of repetitions (four billable Gemini calls per run).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional path to save the benchmark report as JSON.",
    )
    parser.add_argument(
        "--compare",
        type=Path,
        help="Compare average per-operation usage to a saved JSON report.",
    )
    args = parser.parse_args(argv)

    try:
        baseline = _load_report(args.compare) if args.compare else None
        report = asyncio.run(run_benchmark(args.runs))
        if baseline is not None and baseline["model"] != report["model"]:
            raise ValueError(
                "Cannot compare reports from different models "
                f"({baseline['model']} vs {report['model']})"
            )

        _print_report(report, baseline)

        if args.output is not None:
            if (
                args.compare is not None
                and args.output.resolve() == args.compare.resolve()
            ):
                raise ValueError("--output must not overwrite the baseline")
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(
                json.dumps(report, indent=2) + "\n",
                encoding="utf-8",
            )
            print(f"Saved report to {args.output}")
    except (OSError, ValueError) as exc:
        print(f"Benchmark failed: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
