"""Shared git-repository queries for the tx transaction guards.

A transaction lives on a `tx-*` branch cut from the repository's base branch —
the integration branch that transactions merge back into.  The base branch is
the repository's GitHub default branch, read from its local mirror
`refs/remotes/origin/HEAD`.  The mirror is healed by `set_origin_head` (one
network round-trip) at SessionStart when it is missing, and re-synced by the
open/close skills through `print_base`; the hot-path guards only read locally.

Every helper degrades to a no-op value when git is unavailable or a query
fails, so a non-repository session or a missing prerequisite never breaks the
loop.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

TX_BRANCH_RE = re.compile(r"^tx-")
ORIGIN_HEAD_REMEDY = "git remote set-head origin --auto"
FETCH_TRIES = 3


def git(*args: str) -> str | None:
    """Run a git command; stripped stdout on success, None on any failure."""
    try:
        result = subprocess.run(
            ["git", *args], capture_output=True, text=True, check=False
        )
    except OSError:
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def current_branch() -> str | None:
    """The checked-out branch name — `"HEAD"` when detached, None outside a repository."""
    return git("rev-parse", "--abbrev-ref", "HEAD") or None


def is_tx_branch(branch: str) -> bool:
    return bool(TX_BRANCH_RE.match(branch))


def branch_note(branch: str, key: str, directory: str | None = None) -> str | None:
    """A fact tx keeps on a transaction branch — `branch.<name>.tx<key>` in the
    git config, so it goes when the branch goes.  `parent` is the parked
    transaction a branch was opened on, `remote` the branch its pull request
    comes from, `parked` that it is closed and awaits its stack's landing."""
    prefix = ("-C", directory) if directory else ()
    return git(*prefix, "config", "--get", f"branch.{branch}.tx{key}")


def note_branch(branch: str, key: str, value: str) -> bool:
    return git("config", f"branch.{branch}.tx{key}", value) is not None


def is_parked(branch: str, directory: str | None = None) -> bool:
    """A parked transaction is closed: what comes next opens on top of it."""
    return branch_note(branch, "parked", directory) == "true"


def parked_branches() -> list[str]:
    """Every parked transaction branch of this repository."""
    out = git("config", "--get-regexp", r"^branch\..*\.txparked$", "true") or ""
    return [
        line.split()[0][len("branch.") : -len(".txparked")] for line in out.splitlines()
    ]


def parked_notice(branch: str) -> str:
    """The one prescription every guard gives on a parked transaction."""
    return f"'{branch}' is parked — open a transaction on top of it (/tx:open)."


def landed_place(base: str, directory: str | None = None) -> bool:
    """True iff this detached checkout is where a landing left it.

    A landing ends detached on the merged base where another worktree has the
    base branch (stack.settle), and that place is closed as the base is.  git's
    own record of HEAD tells it from any other detached checkout — a bisect, a
    tag under investigation — which the guards leave alone: the last move came
    from a transaction straight to `origin/<base>`, and nothing moved it since.
    """
    prefix = ("-C", directory) if directory else ()
    moved = git(*prefix, "log", "-g", "-1", "--format=%gs", "HEAD") or ""
    return bool(
        re.fullmatch(
            rf"checkout: moving from tx-\S+ to origin/{re.escape(base)}", moved
        )
    )


def landed_notice(base: str) -> str:
    """The one prescription every guard gives there."""
    return (
        f"This checkout stands on the merged '{base}', where a landing left it — "
        "open a transaction first (/tx:open)."
    )


def has_origin() -> bool:
    """Whether an `origin` remote is configured — without one, tx does not apply."""
    return git("remote", "get-url", "origin") is not None


def base_branch() -> str | None:
    """The GitHub default branch, as mirrored by origin/HEAD; None when unset."""
    head = git("symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    if head and head.startswith("origin/"):
        return head[len("origin/") :]
    return None


def set_origin_head() -> bool:
    """Sync origin/HEAD to the remote's default branch (network, one round-trip)."""
    return git("remote", "set-head", "origin", "--auto") is not None


def origin_head_remedy() -> str:
    """The remedy that heals origin/HEAD in this clone — narrow-refspec clones widen first."""
    lines = (git("config", "--get-all", "remote.origin.fetch") or "").splitlines()
    if not lines or "+refs/heads/*:refs/remotes/origin/*" in lines:
        return ORIGIN_HEAD_REMEDY
    return f"git remote set-branches origin '*' && git fetch origin && {ORIGIN_HEAD_REMEDY}"


def resolve_base_or_exit() -> str:
    """Resolve the base branch or exit 1 with the standard guidance."""
    set_origin_head()
    base = base_branch()
    if base is None:
        print(
            "Cannot resolve the GitHub default branch (origin/HEAD). "
            f"Ensure an `origin` remote exists, then run: {origin_head_remedy()}",
            file=sys.stderr,
        )
        raise SystemExit(1)
    return base


def print_base() -> None:
    """CLI for the close skill — resolve and print the base branch.

    Re-syncs the mirror first, so a default-branch change on GitHub is picked
    up at every transaction boundary.  Exit 1 with guidance when unresolvable
    or when a rebase is in progress.
    """
    if rebase_in_progress_branch():
        print(
            "A rebase is in progress — `git rebase --continue` (or --abort) first.",
            file=sys.stderr,
        )
        raise SystemExit(1)
    print(resolve_base_or_exit())


def rebase_cmd(base: str) -> str:
    """The one sync remedy every guard recommends.  `--update-refs` carries the
    parked transactions under the branch along, so a stack moves as one."""
    return f"git fetch origin {base} && git rebase --update-refs origin/{base}"


def ahead_notice(ahead: int, base: str) -> str:
    """The one drift fact every guard reports (first-parent commits = merged PRs)."""
    return f"origin/{base} is {ahead} PR(s) ahead"


def git_dir() -> Path | None:
    out = git("rev-parse", "--absolute-git-dir")
    return Path(out) if out else None


def rebase_in_progress_branch() -> str | None:
    """The branch a paused rebase started from — None when no rebase is in progress."""
    gd = git_dir()
    if gd is None:
        return None
    for kind in ("rebase-merge", "rebase-apply"):
        marker = gd / kind
        if marker.is_dir():
            try:
                ref = (marker / "head-name").read_text(encoding="utf-8").strip()
            except OSError:
                ref = ""
            return ref.removeprefix("refs/heads/") or "(unknown)"
    return None


def pause_marker() -> Path | None:
    """`<git-dir>/tx-pause` — its presence silences the sync nudges.

    /tx:git-sync-off touches it, /tx:git-sync-on removes it (pause.py),
    shielding long-running analysis that a mid-flight rebase would invalidate.
    It lives in the git dir: never committed, scoped per-worktree.
    """
    gd = git_dir()
    return gd / "tx-pause" if gd else None


def sync_paused() -> bool:
    marker = pause_marker()
    return bool(marker and marker.exists())


def fetch(*args: str) -> bool:
    """Fetch from origin.  The worktrees of a repository share its tracking refs,
    so of two fetches at once the slower finds the ref already moved and fails —
    a lost race, not a broken remote.  That failure alone is tried again."""
    for _ in range(FETCH_TRIES):
        try:
            result = subprocess.run(
                ["git", "fetch", "--quiet", *args],
                capture_output=True,
                text=True,
                check=False,
                env={**os.environ, "LC_ALL": "C"},
            )
        except OSError:
            return False
        if result.returncode == 0:
            return True
        if "cannot lock ref" not in result.stderr:
            return False
    return False


def fetch_base(base: str) -> bool:
    return fetch("origin", base)


def base_ahead_count(base: str) -> int | None:
    """First-parent commits on origin/<base> not yet in HEAD (= unmerged PRs).

    None when it cannot be determined (no remote-tracking ref, git failure).
    """
    out = git("rev-list", "--count", "--first-parent", f"origin/{base}", "^HEAD")
    if out is None:
        return None
    try:
        return int(out)
    except ValueError:
        return None
