"""Plugins — converge the marketplace and plugin cache via the claude CLI.

Settings declare the adoption and carry it to collaborators through the
repository; this module converges the current machine deterministically by
installing each plugin, so a single restart loads every component — skills
included — from an already-populated cache.  The claude CLI is resolved from
PATH and, failing that, from its standard install locations, since an init
process whose PATH lacks ~/.local/bin would otherwise miss a claude installed
there.  Without a resolvable claude the declaration alone remains and the cache
is not converged — a settings declaration does not populate the install
registry — so the deferred note directs the user to re-run init once claude is
available.  `claude plugin update` is deliberately unused: it does not
auto-detect scope and exits 0 on failure.

A plugin the marketplace no longer publishes — one that was renamed or
withdrawn — stays installed and fails to load on every session ("not found in
marketplace", measured 2026-12, 2.1.335), while an updated dependent brings
its replacement in by itself.  The same convergence retires it, by name
(settings.RETIRED): what an init does not know it leaves alone.
"""

import json
import shutil
import subprocess
from pathlib import Path

from claude_automata.provision import LOCAL_BIN, Outcome
from claude_automata.settings import (
    MARKETPLACE,
    MARKETPLACE_REPO,
    RETIRED,
    plugin_names,
)

CLAUDE_STANDARD_PATHS = (
    LOCAL_BIN / "claude",
    Path.home() / ".claude" / "local" / "claude",
)

DEFERRED_NOTE = (
    "claude CLI not found — the plugins are declared in settings but not yet "
    "installed; put claude on PATH and re-run init to converge them "
    "(or run `claude plugin install <plugin>@claude-automata --scope project`)"
)


def claude_bin() -> str | None:
    """Absolute path to the claude CLI — PATH first, then standard install
    locations an init process with a bare PATH would miss; None if unfound."""
    return shutil.which("claude") or next(
        (str(path) for path in CLAUDE_STANDARD_PATHS if path.exists()), None
    )


def run_claude(args: list[str], cwd: Path) -> tuple[str | None, str]:
    """claude runner — (stdout, "") on success, (None, one-line reason) on failure."""
    claude = claude_bin()
    if claude is None:
        return None, "claude not found"
    try:
        result = subprocess.run(
            [claude, *args], cwd=cwd, capture_output=True, text=True, check=False
        )
    except OSError:
        return None, "claude not found"
    if result.returncode != 0:
        lines = (result.stderr.strip() or result.stdout.strip()).splitlines()
        return None, lines[-1] if lines else f"claude exited {result.returncode}"
    return result.stdout, ""


def listed(root: Path) -> list[tuple[str, str, bool]] | None:
    """(name, scope, pinned to `root`) for every install of this marketplace's
    plugins on the machine.  None when the probe fails."""
    out, _ = run_claude(["plugin", "list", "--json"], cwd=root)
    if out is None:
        return None
    try:
        return [
            (
                entry["id"].removesuffix(f"@{MARKETPLACE}"),
                entry.get("scope"),
                Path(entry.get("projectPath") or "") == root,
            )
            for entry in json.loads(out)
            if entry.get("id", "").endswith(f"@{MARKETPLACE}")
        ]
    except json.JSONDecodeError, TypeError, AttributeError:
        return None


def retire(
    root: Path, rows: list[tuple[str, str, bool]]
) -> tuple[list[str], list[str]]:
    """Uninstall the retired plugins where this run reaches: the machine-wide
    install and the ones pinned to this repository.  Another repository's is
    its own convergence's."""
    retired, failures = [], []
    for name, scope, here in rows:
        if name not in RETIRED or not (scope == "user" or here):
            continue
        _, reason = run_claude(
            ["plugin", "uninstall", f"{name}@{MARKETPLACE}", "--scope", str(scope)],
            cwd=root,
        )
        (failures if reason else retired).append(
            f"{name}: {reason}" if reason else name
        )
    return retired, failures


def ensure_plugins(root: Path) -> Outcome:
    """One idempotent convergence of the plugin cache for the repo at `root`."""
    if claude_bin() is None:
        return Outcome("plugins", "deferred", DEFERRED_NOTE)
    _, reason = run_claude(["plugin", "marketplace", "add", MARKETPLACE_REPO], cwd=root)
    if reason:
        return Outcome("plugins", "failed", f"marketplace add: {reason}")
    _, reason = run_claude(["plugin", "marketplace", "update", MARKETPLACE], cwd=root)
    if reason:
        return Outcome("plugins", "failed", f"marketplace update: {reason}")
    rows = listed(root)
    retired, failures = retire(root, rows or [])
    present = (
        None
        if rows is None
        else {name for name, scope, here in rows if scope == "project" and here}
    )
    installed = []
    for name in plugin_names():
        if present is not None and name in present:
            continue
        _, reason = run_claude(
            ["plugin", "install", f"{name}@{MARKETPLACE}", "--scope", "project"],
            cwd=root,
        )
        if reason:
            failures.append(f"{name}: {reason}")
        else:
            installed.append(name)
    if failures:
        return Outcome("plugins", "failed", "; ".join(failures))
    done = [
        f"{', '.join(names)} {verb}"
        for names, verb in ((installed, "(project scope)"), (retired, "retired"))
        if names
    ]
    if not done:
        return Outcome("plugins", "ok", "all installed (project scope)")
    return Outcome("plugins", "installed", "; ".join(done))
