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
available.

The same run updates what is installed: `claude plugin update --scope S --json`
names its scope, reports one machine-readable line and exits non-zero on
failure (measured 2026-12, 2.1.335 — an earlier CLI did neither, and init
left updating to a person).

A plugin the marketplace no longer publishes — one that was renamed or
withdrawn — stays installed and fails to load on every session ("not found in
marketplace", measured 2026-12, 2.1.335), while an updated dependent brings
its replacement in by itself.  The same convergence retires it, by name
(settings.RETIRED): what an init does not know it leaves alone.
"""

import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from claude_automata.provision import LOCAL_BIN, Outcome
from claude_automata.settings import (
    CLAUDE_CODE_FLOOR,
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


@dataclass(frozen=True)
class Install:
    """One install of one of this marketplace's plugins, as the CLI lists it."""

    name: str
    scope: str
    project: Path | None
    version: str
    broken: bool


def listed(root: Path) -> list[Install] | None:
    """Every install of this marketplace's plugins on the machine.  None when
    the probe fails."""
    out, _ = run_claude(["plugin", "list", "--json"], cwd=root)
    if out is None:
        return None
    try:
        return [
            Install(
                name=entry["id"].removesuffix(f"@{MARKETPLACE}"),
                scope=str(entry.get("scope")),
                project=Path(entry["projectPath"])
                if entry.get("projectPath")
                else None,
                version=str(entry.get("version")),
                broken=bool(entry.get("errors")),
            )
            for entry in json.loads(out)
            if entry.get("id", "").endswith(f"@{MARKETPLACE}")
        ]
    except json.JSONDecodeError, TypeError, AttributeError:
        return None


def published(root: Path) -> dict[str, str]:
    """name → version the marketplace publishes now, read from the catalog the
    CLI just refreshed.  {} when it cannot be read — then nothing is taken for
    current."""
    out, _ = run_claude(["plugin", "marketplace", "list", "--json"], cwd=root)
    try:
        catalog = next(
            Path(entry["installLocation"])
            for entry in json.loads(out or "[]")
            if entry.get("name") == MARKETPLACE
        )
        entries = json.loads(
            (catalog / ".claude-plugin" / "marketplace.json").read_text()
        )["plugins"]
        return {
            entry["name"]: json.loads(
                (
                    catalog / entry["source"] / ".claude-plugin" / "plugin.json"
                ).read_text()
            )["version"]
            for entry in entries
        }
    except StopIteration, OSError, KeyError, TypeError, json.JSONDecodeError:
        return {}


def update(
    root: Path | None, rows: list[Install]
) -> tuple[dict[str, list[str]], list[str], list[str]]:
    """Bring every install on the machine to the published version: (updated,
    by where it sits; failures; left behind).

    The catalog is the machine's, not a repository's: once it is refreshed, an
    install left behind can stop loading — its dependency renamed or gone
    (measured 2026-12, 2.1.335) — wherever it is.  So the run that refreshes
    it updates them all: each at its own scope, from its own repository.  A
    repository that no longer exists, a managed install, and a plugin the
    catalog does not publish are not this run's.

    Only `updated` is an update.  The CLI also exits 0 on `skipped` — the
    version folder in use by another session, among others — and that install
    is still behind.  Behind machine-wide or in the repository this run
    converges, it fails the run; behind in another repository, it is that
    repository's to finish, and the line says so.
    """
    here = root or Path.cwd()
    current = published(here)
    known = current or dict.fromkeys(plugin_names())
    updated: dict[str, list[str]] = {}
    failures, left = [], []
    for row in rows:
        gone = row.project is not None and not row.project.is_dir()
        if row.name not in known or row.scope == "managed" or gone:
            continue
        if not row.broken and current.get(row.name) == row.version:
            continue
        where = row.scope if row.project is None else str(row.project)
        out, reason = run_claude(
            [
                "plugin",
                "update",
                f"{row.name}@{MARKETPLACE}",
                "--scope",
                row.scope,
                "--json",
            ],
            cwd=row.project or here,
        )
        try:
            result = json.loads((out or "").strip().splitlines()[-1])
        except ValueError, IndexError:
            result = {}
        outcome = result.get("updateOutcome")
        if outcome == "updated":
            old, new = result.get("oldVersion", row.version), result.get("newVersion")
            updated.setdefault(where, []).append(f"{row.name} {old} -> {new}")
        elif outcome != "up_to_date":
            why = reason or result.get("message") or f"update reported {outcome}"
            mine = row.project is None or row.project == root
            (failures if mine else left).append(f"{row.name} ({where}): {why}")
    return updated, failures, left


def retire(root: Path | None, rows: list[Install]) -> tuple[list[str], list[str]]:
    """Uninstall the retired plugins where this run reaches: the machine-wide
    install, and the ones pinned to the repository it converges.  Another
    repository's is its own convergence's — uninstalling there rewrites that
    repository's settings."""
    retired, failures = [], []
    for row in rows:
        mine = row.scope == "user" or (root is not None and row.project == root)
        if row.name not in RETIRED or not mine:
            continue
        _, reason = run_claude(
            ["plugin", "uninstall", f"{row.name}@{MARKETPLACE}", "--scope", row.scope],
            cwd=root or Path.cwd(),
        )
        (failures if reason else retired).append(
            f"{row.name}: {reason}" if reason else row.name
        )
    return retired, failures


def ensure_claude() -> Outcome | None:
    """Claude Code itself, held against the release the plugins run on.  None
    when no claude is found — ensure_plugins reports that."""
    out, reason = run_claude(["--version"], cwd=Path.cwd())
    if out is None:
        return None if claude_bin() is None else Outcome("claude", "failed", reason)
    release = out.split()[0] if out.split() else ""
    try:
        found = tuple(int(part) for part in release.split("."))
    except ValueError:
        return Outcome("claude", "ok", out.strip())
    if found < CLAUDE_CODE_FLOOR:
        floor = ".".join(map(str, CLAUDE_CODE_FLOOR))
        return Outcome(
            "claude",
            "failed",
            f"{release} is older than the plugins run on (>= {floor}) —"
            " update Claude Code (claude update) and run init again",
        )
    return Outcome("claude", "ok", release)


HELD_NOTE = (
    "left as they are until Claude Code is updated — a marketplace refreshed"
    " under a Claude Code the plugins do not run on leaves them unable to load"
)


def ensure_plugins(root: Path | None) -> Outcome:
    """One idempotent convergence of the plugin cache: the machine's installs
    brought to the published versions and the retired ones removed — and, for
    the repository at `root`, its own made complete.  With no repository
    (`update`), the machine alone."""
    if claude_bin() is None:
        return Outcome("plugins", "deferred", DEFERRED_NOTE)
    here = root or Path.cwd()
    _, reason = run_claude(["plugin", "marketplace", "add", MARKETPLACE_REPO], cwd=here)
    if reason:
        return Outcome("plugins", "failed", f"marketplace add: {reason}")
    _, reason = run_claude(["plugin", "marketplace", "update", MARKETPLACE], cwd=here)
    if reason:
        return Outcome("plugins", "failed", f"marketplace update: {reason}")
    rows = listed(here)
    updated, failures, left = update(root, rows or [])
    retired, more = retire(root, rows or [])
    failures += more
    present = (
        None
        if rows is None
        else {
            row.name for row in rows if row.scope == "project" and row.project == root
        }
    )
    installed = []
    for name in plugin_names() if root is not None else ():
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
        f"{verb}: {said}"
        for verb, said in (
            (
                "updated",
                "; ".join(
                    f"{where} ({', '.join(moved)})" for where, moved in updated.items()
                ),
            ),
            ("installed (project scope)", ", ".join(installed)),
            ("retired", ", ".join(retired)),
            ("still behind in other repositories — run init there", "; ".join(left)),
        )
        if said
    ]
    if not done:
        current = "all installed and current" if root is not None else "all current"
        return Outcome("plugins", "ok", current)
    return Outcome("plugins", "installed", " | ".join(done))
