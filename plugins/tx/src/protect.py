"""PreToolUse(Edit|Write|NotebookEdit) guard — block edits to tracked files on the base branch.

Invariant: the base branch (the GitHub default branch) holds only what merged
through a transaction, so its tracked files may not be edited in place — open a
transaction first.  A parked transaction is closed the same way: what comes
next is edited in a transaction opened on top of it.  So is the place a landing
leaves a linked worktree on: the merged base, detached.  Untracked targets stay allowed: paths outside the worktree,
gitignored paths, and not-yet-tracked new files.  A single
`git ls-files --error-unmatch` decides all three.  When the path or payload is
unclear the block stands (fail-closed) so the protection invariant holds.
This is a hot path: it reads only the local origin/HEAD mirror, never the
network; an unresolvable base disables the guard (SessionStart warns about it).
"""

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
    """True only when the target is confirmed outside git tracking."""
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
