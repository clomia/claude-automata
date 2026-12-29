"""What the guards ask of git. Outside a repository, or without git, every answer is a
harmless one."""

import os
import re
import subprocess
import sys
from pathlib import Path

TX_BRANCH_RE = re.compile(r"^tx-")
ORIGIN_HEAD_REMEDY = "git remote set-head origin --auto"
FETCH_TRIES = 3


def git(*args: str) -> str | None:
    """stdout, or None on any failure."""
    try:
        result = subprocess.run(
            ["git", *args], capture_output=True, text=True, check=False
        )
    except OSError:
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def current_branch() -> str | None:
    """ "HEAD" when detached."""
    return git("rev-parse", "--abbrev-ref", "HEAD") or None


def is_tx_branch(branch: str) -> bool:
    return bool(TX_BRANCH_RE.match(branch))


def branch_note(branch: str, key: str, directory: str | None = None) -> str | None:
    """A fact tx keeps on a transaction branch, in the git config, so it goes when the
    branch goes."""
    prefix = ("-C", directory) if directory else ()
    return git(*prefix, "config", "--get", f"branch.{branch}.tx{key}")


def note_branch(branch: str, key: str, value: str) -> bool:
    return git("config", f"branch.{branch}.tx{key}", value) is not None


def is_parked(branch: str, directory: str | None = None) -> bool:
    return branch_note(branch, "parked", directory) == "true"


def parked_branches() -> list[str]:
    out = git("config", "--get-regexp", r"^branch\..*\.txparked$", "true") or ""
    return [
        line.split()[0][len("branch.") : -len(".txparked")] for line in out.splitlines()
    ]


def parked_notice(branch: str) -> str:
    return f"'{branch}' is parked — open a transaction on top of it (/tx:open), or land the stack (/tx:close)."


def landed_place(base: str, directory: str | None = None) -> bool:
    """Whether a landing left this detached checkout here: the last move of HEAD came
    from a transaction straight to `origin/<base>`. A bisect or a tag under study is
    none."""
    prefix = ("-C", directory) if directory else ()
    moved = git(*prefix, "log", "-g", "-1", "--format=%gs", "HEAD") or ""
    return bool(
        re.fullmatch(
            rf"checkout: moving from tx-\S+ to origin/{re.escape(base)}", moved
        )
    )


def landed_notice(base: str) -> str:
    return (
        f"This checkout stands on the merged '{base}', where a landing left it — "
        "open a transaction first (/tx:open)."
    )


def has_origin() -> bool:
    return git("remote", "get-url", "origin") is not None


def base_branch() -> str | None:
    """As the local mirror of the remote's default branch has it."""
    head = git("symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    if head and head.startswith("origin/"):
        return head[len("origin/") :]
    return None


def set_origin_head() -> bool:
    return git("remote", "set-head", "origin", "--auto") is not None


def origin_head_remedy() -> str:
    """A clone of one branch has to widen its refspec first."""
    lines = (git("config", "--get-all", "remote.origin.fetch") or "").splitlines()
    if not lines or "+refs/heads/*:refs/remotes/origin/*" in lines:
        return ORIGIN_HEAD_REMEDY
    return f"git remote set-branches origin '*' && git fetch origin && {ORIGIN_HEAD_REMEDY}"


def resolve_base_or_exit() -> str:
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
    if rebase_in_progress_branch():
        print(
            "A rebase is in progress — `git rebase --continue` (or --abort) first.",
            file=sys.stderr,
        )
        raise SystemExit(1)
    print(resolve_base_or_exit())


def rebase_cmd(base: str) -> str:
    """`--update-refs` carries the parked transactions along."""
    return f"git fetch origin {base} && git rebase --update-refs origin/{base}"


def ahead_notice(ahead: int, base: str) -> str:
    return f"origin/{base} is {ahead} PR(s) ahead"


def git_dir() -> Path | None:
    out = git("rev-parse", "--absolute-git-dir")
    return Path(out) if out else None


def rebase_in_progress_branch() -> str | None:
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
    """In the git dir: never committed, one per worktree."""
    gd = git_dir()
    return gd / "tx-pause" if gd else None


def sync_paused() -> bool:
    marker = pause_marker()
    return bool(marker and marker.exists())


def fetch(*args: str) -> bool:
    """Worktrees share the tracking refs, so of two fetches at once the slower fails.
    That loss alone is tried again."""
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
    """First-parent commits, so pull requests. None when it cannot be told."""
    out = git("rev-list", "--count", "--first-parent", f"origin/{base}", "^HEAD")
    if out is None:
        return None
    try:
        return int(out)
    except ValueError:
        return None
