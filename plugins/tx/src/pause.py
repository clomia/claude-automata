"""/tx:git-sync-off and -on."""

import json
import sys
from pathlib import Path
from typing import NoReturn

from src.repo import pause_marker


def block_expansion(reason: str) -> NoReturn:
    sys.stdout.write(
        json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False)
    )
    sys.exit(0)


def resolve_marker(command: str) -> Path:
    """Outside a repository the expansion is blocked, so its
    body claims nothing."""
    try:
        event = json.loads(sys.stdin.read())
    except json.JSONDecodeError, OSError:
        sys.exit(0)
    if not isinstance(event, dict) or event.get("command_name", "") != command:
        sys.exit(0)
    marker = pause_marker()
    if marker is None:
        block_expansion("Not a git repository — tx sync cannot be toggled here.")
    return marker


def off() -> None:
    resolve_marker("tx:git-sync-off").touch()


def on() -> None:
    resolve_marker("tx:git-sync-on").unlink(missing_ok=True)
