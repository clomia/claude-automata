"""Converge the marketplace and the installed plugins through the claude CLI. Settings
declare a plugin; they do not install it."""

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
    """PATH first, then where its installers put it: an init process may have a bare
    PATH."""
    return shutil.which("claude") or next(
        (str(path) for path in CLAUDE_STANDARD_PATHS if path.exists()), None
    )


def run_claude(args: list[str], cwd: Path) -> tuple[str | None, str]:
    """(stdout, "") or (None, a one-line reason)."""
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
    name: str
    scope: str
    project: Path | None
    version: str
    broken: bool


def listed(root: Path) -> list[Install] | None:
    """None when the CLI cannot be asked."""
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
    """{} when it cannot be read: then nothing counts as current."""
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
    """Every install on the machine, since the catalog they load from is the machine's:
    one left behind may stop loading. Only the outcome `updated` is an update — the
    CLI also exits 0 on `skipped`. What stays behind elsewhere is told, and is that
    repository's to finish. Returns (updated, failures, left behind)."""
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


def ensure_claude() -> Outcome | None:
    """None when there is no claude; ensure_plugins says so."""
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


def ensure_plugins(root: Path | None, install: bool) -> Outcome:
    """An install of `root`'s own left behind fails the run: whatever it then said of
    that repository would be false."""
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
    present = (
        None
        if rows is None
        else {
            row.name for row in rows if row.scope == "project" and row.project == root
        }
    )
    installed = []
    for name in plugin_names() if install else ():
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
            ("still behind in other repositories — run init there", "; ".join(left)),
        )
        if said
    ]
    if not done:
        current = "all installed and current" if install else "all current"
        return Outcome("plugins", "ok", current)
    return Outcome("plugins", "installed", " | ".join(done))
