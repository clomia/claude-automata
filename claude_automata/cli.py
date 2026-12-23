"""CLI — `init` converges a repository, and the machine with it, on the installed
state; `update` converges the machine alone."""

import argparse
import json
import subprocess
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from claude_automata import plugins, provision, settings


def git_root() -> Path | None:
    result = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=False,
    )
    return Path(result.stdout.strip()) if result.returncode == 0 else None


def read_json(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


CONVERGED = provision.SHARE / "converged.json"


def record_convergence(versions: dict[str, str]) -> bool:
    """Leave the fact version-up holds a session against: what this machine
    converged to — the plugin versions, and what init writes into a
    repository's settings, as data.  True once it is written.  With no
    versions to name — the catalog could not be read — there is no fact to
    leave.

    The record is the machine's, not a checkout's: a repository converges
    through its own history, and any checkout of it — a fresh clone, a linked
    worktree — is held against the same record by its settings alone."""
    if not versions:
        return False
    record = {
        "versions": versions,
        "requires": [[list(path), value] for path, value in settings.requirements()],
        "refuses": [[list(path), list(values)] for path, values in settings.REFUSED],
        "hooks": [list(hook) for hook in settings.HOOKS],
    }
    scratch = CONVERGED.with_name(CONVERGED.name + ".tmp")
    try:
        CONVERGED.parent.mkdir(parents=True, exist_ok=True)
        scratch.write_text(json.dumps(record, indent=2) + "\n")
        scratch.replace(CONVERGED)
    except OSError:
        scratch.unlink(missing_ok=True)
        return False
    return True


def own_version() -> str:
    try:
        return version("claude-automata")
    except PackageNotFoundError:
        return "source"


def init() -> int:
    print(f"claude-automata {own_version()}")
    root = git_root()
    if root is None:
        print(
            "error: not inside a git repository — run init at your project root",
            file=sys.stderr,
        )
        return 1

    path = root / ".claude" / "settings.json"
    try:
        current = read_json(path)
    except json.JSONDecodeError as error:
        print(
            f"error: {path} is not valid JSON ({error}) — fix it and rerun",
            file=sys.stderr,
        )
        return 1
    desired = settings.merged(current)
    notes = []
    if desired == current:
        print(f"{'settings':<10} ok {path}")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(desired, indent=2) + "\n")
        print(f"{'settings':<10} written {path}")
        notes.append("restart running Claude Code sessions to pick up the new settings")

    local_path = root / ".claude" / "settings.local.json"
    try:
        local = read_json(local_path)
    except json.JSONDecodeError:
        local = {}
        notes.append(
            f"{local_path} is not valid JSON — could not check it for overrides"
        )
    if conflicts := settings.overridden(local):
        notes.append(
            f"settings.local.json overrides {', '.join(conflicts)} — remove them there, or init's values will not apply"
        )

    statuses = machine(root, notes, install=True)
    if not statuses & {"failed", "deferred"}:
        record_convergence(plugins.published(root))
    return 1 if "failed" in statuses else 0


def machine(root: Path | None, notes: list[str], *, install: bool) -> set[str]:
    """Converge what is the machine's — the tools, Claude Code, the plugins —
    and, with `install`, the plugins the repository at `root` lacks; print
    every line and return the statuses."""
    outcomes = provision.ensure_all()
    claude = plugins.ensure_claude()
    if claude is not None:
        outcomes.append(claude)
    if claude is not None and claude.status == "failed":
        outcomes.append(provision.Outcome("plugins", "deferred", plugins.HELD_NOTE))
    else:
        outcomes.append(plugins.ensure_plugins(root, install))
    for outcome in outcomes:
        print(f"{outcome.tool:<10} {outcome.status} {outcome.note}".rstrip())
    notes += [
        note
        for note in (provision.gh_auth_note(), provision.path_note(outcomes))
        if note
    ]
    for note in notes:
        print(f"{'note':<10} {note}")
    return {outcome.status for outcome in outcomes}


def update() -> int:
    """The machine alone: its plugins and the tools they expect, and the
    record of having converged to them.  No repository is written — the one a
    session sits in may never have adopted claude-automata.

    A machine nobody attends — a fleet worker, whose checkout must stay as it
    is — takes its record this way; the repository it runs converged through
    its own pull request.  Run inside a repository, update also says whether
    that checkout holds what init writes."""
    print(f"claude-automata {own_version()}")
    root = git_root()
    statuses = machine(root, [], install=False)
    recorded = not statuses & {"failed", "deferred"} and record_convergence(
        plugins.published(root or Path.cwd())
    )
    if root is not None and recorded:
        observe(root)
    return 1 if "failed" in statuses else 0


def observe(root: Path) -> None:
    """Say where the repository stands against the record just written: one
    whose settings init would leave as they are starts its sessions without a
    notice; one that adopted the plugins and differs is init's to converge."""
    try:
        current = read_json(root / ".claude" / "settings.json")
    except json.JSONDecodeError:
        return
    if settings.merged(current) == current:
        print(f"{'repository':<10} ok converged as it stands — recorded")
    elif settings.adopted(current):
        print(
            f"{'repository':<10} behind its settings are not what init writes —"
            " init converges it"
        )


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="claude-automata",
        description="Setup CLI for the claude-automata ecosystem",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser(
        "init",
        help="converge this repository, and the machine with it: settings, plugins, tools",
    )
    commands.add_parser(
        "update",
        help="bring this machine's plugins and tools up to date — writes no repository",
    )
    command = parser.parse_args().command
    sys.exit({"init": init, "update": update}[command]())
