def select_source_excerpt(
    source: str,
    line_number: int | None,
    *,
    max_characters: int,
    context_lines: int = 60,
) -> tuple[str, int]:
    lines = source.splitlines(keepends=True)

    if not lines:
        return "", 1

    if line_number is not None and 1 <= line_number <= len(lines):
        target_index = line_number - 1
        start = max(0, target_index - context_lines)
        end = min(len(lines), target_index + context_lines + 1)
    else:
        target_index = None
        start = 0
        end = min(len(lines), context_lines * 2)

    excerpt = "".join(lines[start:end])

    if len(excerpt) <= max_characters:
        return excerpt, start + 1

    if target_index is None:
        return excerpt[:max_characters], start + 1

    target_offset = sum(len(line) for line in lines[start:target_index])
    excerpt_start = max(
        0,
        min(target_offset - max_characters // 2, len(excerpt) - max_characters),
    )
    prefix = excerpt[:excerpt_start]
    return (
        excerpt[excerpt_start : excerpt_start + max_characters],
        start + prefix.count("\n") + 1,
    )
