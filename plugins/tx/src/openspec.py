"""The pinned openspec CLI. PIN is its only home but for the seeded workflow, which a
test holds to it. A directory without the scaffold is refused: the bare CLI would
make one."""

import os
import sys
from pathlib import Path
from typing import NoReturn

from src.repo import git

PIN = "2.3.0"
NPX_MISSING = "npx not found — tx runs the OpenSpec CLI on Node.js >= 26."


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
    try:
        os.execvp("npx", ["npx", "--yes", f"@fission-ai/openspec@{PIN}", *sys.argv[1:]])
    except FileNotFoundError:
        print(NPX_MISSING, file=sys.stderr)
        sys.exit(1)
