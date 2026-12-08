
SUPPORTED_TEST_COMMANDS = {
    "pytest": ["python", "-m", "pytest", "-q"],
}


def resolve_test_command(
    test_commands: list[str],
) -> list[str] | None:
    for command in test_commands:
        normalized_command = command.strip().lower()

        if normalized_command in SUPPORTED_TEST_COMMANDS:
            return SUPPORTED_TEST_COMMANDS[normalized_command].copy()

    return None
