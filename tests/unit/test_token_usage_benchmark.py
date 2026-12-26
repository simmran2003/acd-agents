import pytest

from app.benchmarks.token_usage import (
    EXPECTED_OPERATIONS,
    _build_report,
    _format_delta,
)


def test_build_report_summarizes_actual_usage_by_operation():
    calls = [
        {
            "run": run,
            "operation": operation,
            "model": "test-model",
            "input_tokens": 100 + run,
            "output_tokens": 20,
            "total_tokens": 120 + run,
        }
        for run in (1, 2)
        for operation in EXPECTED_OPERATIONS
    ]

    report = _build_report("test-model", 2, calls)

    assert report["average_tokens_by_operation"]["bug_detection"] == {
        "input_tokens": 101.5,
        "output_tokens": 20.0,
        "total_tokens": 121.5,
    }
    assert report["average_tokens_per_run"] == {
        "input_tokens": 406.0,
        "output_tokens": 80.0,
        "total_tokens": 486.0,
    }


def test_build_report_rejects_missing_usage_records():
    calls = [
        {
            "run": 1,
            "operation": operation,
            "model": "test-model",
            "input_tokens": 100,
            "output_tokens": 20,
            "total_tokens": 120,
        }
        for operation in EXPECTED_OPERATIONS[:3]
    ]

    with pytest.raises(ValueError, match="expected 4, got 3"):
        _build_report("test-model", 1, calls)


def test_build_report_rejects_incomplete_usage_metadata():
    calls = [
        {
            "run": 1,
            "operation": operation,
            "model": "test-model",
            "input_tokens": 100,
            "output_tokens": 20,
            "total_tokens": None if operation == "patch_generation" else 120,
        }
        for operation in EXPECTED_OPERATIONS
    ]

    with pytest.raises(ValueError, match="incomplete token usage metadata"):
        _build_report("test-model", 1, calls)


def test_format_delta_reports_token_and_percentage_change():
    assert _format_delta(90, 100) == "-10.0 tokens (-10.0%)"
    assert _format_delta(10, 0) == "+10.0 tokens"
