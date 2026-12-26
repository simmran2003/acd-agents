from app.repository.source_context import select_source_excerpt


def test_source_excerpt_is_centered_around_bug_line():
    source = "".join(f"line {line}\n" for line in range(1, 201))

    excerpt, start_line = select_source_excerpt(
        source,
        150,
        max_characters=10_000,
        context_lines=10,
    )

    assert start_line == 140
    assert "line 150\n" in excerpt
    assert "line 100\n" not in excerpt


def test_source_excerpt_respects_character_budget():
    source = "".join(f"{line:04d} " + "x" * 100 + "\n" for line in range(1, 101))

    excerpt, _ = select_source_excerpt(
        source,
        50,
        max_characters=1_000,
        context_lines=40,
    )

    assert len(excerpt) == 1_000
    assert "0049 " in excerpt or "0050 " in excerpt


def test_source_excerpt_falls_back_to_file_start_without_valid_line():
    source = "first line\nsecond line\nthird line\n"

    excerpt, start_line = select_source_excerpt(
        source,
        None,
        max_characters=100,
        context_lines=2,
    )

    assert start_line == 1
    assert excerpt == source
