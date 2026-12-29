"""The two checks of the seeded workflow, made here before a transaction is published.
The workflow's own copy is the one that runs. Its pull request then says so, and GitHub
skips them on a private repository, where it counts every job as a minute."""

import os
import subprocess
import sys
import textwrap
from pathlib import Path

from src.openspec import PIN
from src.repo import git
from src.seed import WORKFLOW_TARGET, workflow_source

# The workflow's `if:` looks for the words in the pull request's body.
MARK = "<!-- tx: memory-check passed before this was published -->"


def form_check() -> str:
    lines = workflow_source().read_text(encoding="utf-8").splitlines()
    script = [line.strip() for line in lines]
    start = script.index("python3 - <<'PY'")
    return textwrap.dedent("\n".join(lines[start + 1 : script.index("PY", start)]))


def memory_check(base: str) -> tuple[bool, str]:
    """(whether both were made, what failed). A repository without the workflow has
    neither."""
    root = Path(git("rev-parse", "--show-toplevel") or ".")
    if not (root / WORKFLOW_TARGET).exists():
        return False, ""
    env = {**os.environ, "BASE": f"origin/{base}"}
    checks = [([sys.executable, "-"], form_check())]
    if (root / "openspec/config.yaml").exists():
        validate = (
            f"@fission-ai/openspec@{PIN} validate --all --strict --no-interactive"
        )
        checks.append((["npx", "--yes", *validate.split()], ""))
    for command, script in checks:
        try:
            done = subprocess.run(
                command,
                input=script,
                capture_output=True,
                text=True,
                cwd=root,
                env=env,
                check=False,
            )
        except OSError:
            return False, ""  # no npx here: GitHub makes them
        if done.returncode != 0:
            said = (done.stdout + done.stderr).splitlines()
            return False, "\n".join(line for line in said if line[:1] not in ("", "✓"))
    return True, ""
