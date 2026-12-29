"""The pinned openspec CLI. PIN is its only home but for the seeded workflow, which a
test holds to it. A directory without the scaffold is refused: the bare CLI would
make one."""

import os
import sys
from pathlib import Path
from typing import NoReturn

from src.repo import base_branch, current_branch, git, is_tx_branch

PIN = "2.3.0"
ARCHIVE = "openspec/changes/archive"
NPX_MISSING = "npx not found — tx runs the OpenSpec CLI on Node.js >= 26."


def clear_landed() -> None:
    """Take out of the tree the archived changes the base already has: the commit that
    landed each keeps its papers."""
    base, branch = base_branch(), current_branch()
    if base is None or branch is None or not is_tx_branch(branch):
        return
    archived = git(
        "ls-tree", "-d", "-z", "--name-only", f"origin/{base}", f"{ARCHIVE}/"
    )
    names = filter(None, (archived or "").split("\0"))
    landed = [name for name in names if Path(name).is_dir()]
    if not landed:
        return
    if git("--literal-pathspecs", "rm", "-r", "--quiet", "--", *landed) is None:
        said = f"{ARCHIVE} stays as it is: git could not take the landed changes out."
    else:
        said = (
            f"{len(landed)} landed change(s) left {ARCHIVE}:"
            " the commit that landed each keeps its papers."
        )
    print(said, file=sys.stderr, flush=True)


def main() -> NoReturn:
    root = git("rev-parse", "--show-toplevel")
    if root is None:
        print(
            "openspec commands run inside a git repository — the cwd is outside one.",
            file=sys.stderr,
        )
        sys.exit(1)
    os.chdir(root)
    if not Path("openspec/config.yaml").exists():
        print(
            f"no openspec scaffold at {root} — seed it via /tx:open, "
            "or cd back to the project repository.",
            file=sys.stderr,
        )
        sys.exit(1)
    if sys.argv[1:2] == ["archive"] and os.environ.get("TX_CLEAR_ARCHIVE") == "1":
        clear_landed()
    try:
        os.execvp("npx", ["npx", "--yes", f"@fission-ai/openspec@{PIN}", *sys.argv[1:]])
    except FileNotFoundError:
        print(NPX_MISSING, file=sys.stderr)
        sys.exit(1)
