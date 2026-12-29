"""Deterministic preflight and branch cut for /tx:open.

The open skill states the opened-branch fact; this entry point owns reaching
it.  A transaction opens on the base — cut from the latest `origin/<base>`,
fail-closed on a failed fetch: the integrity boundary must not open on a stale
base — or on a parked transaction, cut from its head: the new one joins the
stack and lands with it.  A checkout that holds nothing the base does not is as
good as the base: git lets one worktree at a time have the base branch, so a
linked worktree stands detached on it, or on a fresh branch of its own.
"""

import re
import subprocess
import sys

from src.repo import (
    current_branch,
    fetch_base,
    git,
    is_parked,
    is_tx_branch,
    note_branch,
    resolve_base_or_exit,
)

# subset of the openspec change-name grammar — keeps slug ≒ change-id satisfiable
SLUG_RE = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")


def main() -> None:
    if len(sys.argv) != 2 or not SLUG_RE.fullmatch(sys.argv[1]):
        print(
            "usage: open-tx <slug> (short kebab-case, starts with a letter)",
            file=sys.stderr,
        )
        raise SystemExit(1)
    slug = sys.argv[1]

    base = resolve_base_or_exit()

    branch = current_branch()
    stacking = branch is not None and is_parked(branch)
    if branch != base and not stacking:
        refusal = None
        if branch and is_tx_branch(branch):
            refusal = f"'{branch}' is still open — close it first (/tx:close)."
        elif git("merge-base", "--is-ancestor", "HEAD", f"origin/{base}") is None:
            refusal = (
                f"On '{branch}', which holds commits the base '{base}' does not —"
                f" switch to '{base}' first, or, where another worktree has it"
                f" checked out: git switch --detach origin/{base}"
            )
        if refusal:
            print(refusal, file=sys.stderr)
            raise SystemExit(1)

    status = subprocess.run(
        ["git", "status", "--porcelain"], capture_output=True, text=True, check=False
    )
    if status.returncode != 0 or status.stdout.strip():
        print(
            "Working tree is not clean: stash the changes (git stash -u) or drop them first.",
            file=sys.stderr,
        )
        raise SystemExit(1)

    if not stacking and not fetch_base(base):
        print(
            f"git fetch origin {base} failed — check the remote and retry.",
            file=sys.stderr,
        )
        raise SystemExit(1)

    start = branch if stacking else f"origin/{base}"
    switch = subprocess.run(
        ["git", "switch", "-c", f"tx-{slug}", start],
        capture_output=True,
        text=True,
        check=False,
    )
    if switch.returncode != 0:
        sys.stderr.write(switch.stderr)
        raise SystemExit(1)
    if stacking:
        note_branch(f"tx-{slug}", "parent", branch)

    print(f"tx-{slug} cut from {start}")
