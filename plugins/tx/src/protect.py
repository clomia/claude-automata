"""Block edits to tracked files where the base is checked out or a transaction is
parked. When it cannot tell, it blocks. It never touches the network."""

import json
import sys

from src.repo import (
    base_branch,
    current_branch,
    git,
    is_parked,
    landed_notice,
    landed_place,
    parked_notice,
)


def target_path() -> str | None:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError, OSError:
        return None
    tool_input = payload.get("tool_input", {})
    return tool_input.get("file_path") or tool_input.get("notebook_path") or None


def untracked(target: str) -> bool:
    return git("ls-files", "--error-unmatch", "--", target) is None


def main() -> None:
    target = target_path()  # also drains stdin
    branch = current_branch()
    if branch is None:
        return
    base = base_branch()
    if branch == base:
        reason = f"'{branch}' is protected — open a transaction first (/tx:open)."
    elif branch == "HEAD" and base and landed_place(base):
        reason = landed_notice(base)
    elif is_parked(branch):
        reason = parked_notice(branch)
    else:
        return

    if target is not None and untracked(target):
        return

    print(f"[branch-protect-block] {reason}", file=sys.stderr)
    sys.exit(2)


if __name__ == "__main__":
    main()
