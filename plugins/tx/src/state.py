"""SessionStart guard — surface branch state: protected branch, stale transaction, base ahead.

This is the one guard that pays for network: it heals a missing origin/HEAD
mirror (set_origin_head) and fetches the base to measure drift.  The hot-path
guards read the mirror this guard and the skills maintain.  The sync pause
silences only the rebase pressure (the ahead warning) — protected-branch and
stale-transaction warnings still surface while it lingers.
"""

import json
import re
import sys
from datetime import UTC, datetime, timedelta

from src.repo import (
    ahead_notice,
    base_ahead_count,
    base_branch,
    current_branch,
    fetch_base,
    git,
    has_origin,
    is_parked,
    is_tx_branch,
    landed_notice,
    landed_place,
    origin_head_remedy,
    parked_branches,
    rebase_cmd,
    rebase_in_progress_branch,
    set_origin_head,
    sync_paused,
)

TX_AGE_LIMIT = timedelta(hours=24)
BASE_AHEAD_THRESHOLD = 1
REFLOG_TIMESTAMP_RE = re.compile(r"@\{([^}]+)\}")


def tx_open_time(branch: str) -> datetime | None:
    """Timestamp of the branch's oldest reflog entry — when the transaction opened."""
    out = git("reflog", "show", "--date=iso-strict", branch)
    if not out:
        return None
    match = REFLOG_TIMESTAMP_RE.search(out.splitlines()[-1])
    if not match:
        return None
    try:
        return datetime.fromisoformat(match.group(1))
    except ValueError:
        return None


def build_messages(branch: str, base: str, paused: bool) -> list[str]:
    if branch == "HEAD":
        rebasing = rebase_in_progress_branch()
        if rebasing:
            return [
                (
                    f"[branch-state-warn] A rebase on '{rebasing}' is paused mid-conflict — "
                    "resolve and `git rebase --continue`, or `git rebase --abort`."
                )
            ]
        if landed_place(base):
            return [f"[branch-state-warn] {landed_notice(base)}"]
        return []  # plain detached is an investigation state — tx prescriptions do not apply
    if branch == base:
        messages = [
            f"[branch-state-warn] You are on '{branch}' (protected). Open a transaction first: /tx:open"
        ]
        if parked := parked_branches():
            messages.append(
                f"[branch-state-warn] Parked, not landed: {', '.join(parked)}. Switch to"
                " the top one to open the next transaction on it, or to land the stack"
                " (/tx:close)."
            )
        return messages

    messages: list[str] = []

    if is_parked(branch):
        messages.append(
            f"[branch-state-warn] '{branch}' is parked. Open the next transaction on top"
            " (/tx:open), or land the stack (/tx:close)."
        )
    elif is_tx_branch(branch):
        opened_at = tx_open_time(branch)
        if opened_at:
            age = datetime.now(UTC) - opened_at.astimezone(UTC)
            if age > TX_AGE_LIMIT:
                hours = int(age.total_seconds() // 3600)
                messages.append(
                    f"[branch-state-warn] This transaction has been open for {hours}h. "
                    "Reach an integral point and close it; reopen for the rest."
                )

    if paused:
        messages.append(
            "[branch-state-warn] tx git-sync is off (protecting long-running "
            "analysis). If that work is done, ask the user to run /tx:git-sync-on."
        )
        return messages

    fetch_ok = fetch_base(base)
    ahead = base_ahead_count(base)
    if ahead is not None and ahead >= BASE_AHEAD_THRESHOLD:
        message = (
            f"[branch-state-warn] {ahead_notice(ahead, base)}. "
            f"Resolve conflict risk before continuing: {rebase_cmd(base)}"
        )
        if not fetch_ok:
            message += " (fetch failed — local view)"
        messages.append(message)

    return messages


def emit(context: str) -> None:
    json.dump(
        {
            "hookSpecificOutput": {
                "hookEventName": "SessionStart",
                "additionalContext": context,
            }
        },
        sys.stdout,
    )


def main() -> None:
    try:
        event = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        event = {}
    if isinstance(event, dict) and event.get("agent_id"):
        return  # a subagent's compaction — the branch is the main agent's to keep

    branch = current_branch()
    if not branch or not has_origin():
        return  # not a repository, or no origin remote — tx does not apply

    base = base_branch()
    if base is None:
        set_origin_head()
        base = base_branch()
    if base is None:
        emit(
            "[branch-state-warn] Cannot resolve the GitHub default branch "
            f"(origin/HEAD is unset). Run: {origin_head_remedy()} "
            "— tx guards stay off until it resolves."
        )
        return

    messages = build_messages(branch, base, sync_paused())
    if not messages:
        return

    emit("\n".join(messages))


if __name__ == "__main__":
    main()
