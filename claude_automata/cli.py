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


def home(root: Path) -> Path:
    """The key a convergence is recorded under: the repository's main working
    tree, which its linked worktrees share — or its git directory, where
    there is none."""
    result = subprocess.run(
        [
            "git",
            "-C",
            str(root),
            "rev-parse",
            "--path-format=absolute",
            "--git-common-dir",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0 or not result.stdout.strip():
        return root.resolve()
    common = Path(result.stdout.strip()).resolve()
    return common.parent if common.name == ".git" else common


def record_convergence(root: Path, versions: dict[str, str]) -> bool:
    """Leave the fact version-up holds a session's plugins against: the
    versions this repository converged at, on this machine — True once it is
    written.  With no versions to name — the catalog could not be read — there
    is no fact to leave."""
    if not versions:
        return False
    try:
        records = read_json(CONVERGED)
    except json.JSONDecodeError:
        records = {}
    records[str(home(root))] = versions
    scratch = CONVERGED.with_name(CONVERGED.name + ".tmp")
    try:
        CONVERGED.parent.mkdir(parents=True, exist_ok=True)
        scratch.write_text(json.dumps(records, indent=2) + "\n")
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
        record_convergence(root, plugins.published(root))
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
    """The machine alone: its plugins and the tools they expect.  No
    repository is written — the one a session sits in may never have adopted
    claude-automata.

    Run inside a repository that already holds everything init writes, it
    records that repository as converged on this machine: the repository
    converged through its own pull request, and a machine nobody attends — a
    fleet worker, whose checkout must stay as it is — takes its record by
    observing."""
    print(f"claude-automata {own_version()}")
    root = git_root()
    statuses = machine(root, [], install=False)
    if root is not None and not statuses & {"failed", "deferred"}:
        observe(root)
    return 1 if "failed" in statuses else 0


def observe(root: Path) -> None:
    """Record the repository's convergence where init would change nothing in
    it; where it adopted the plugins and init would, say so."""
    try:
        current = read_json(root / ".claude" / "settings.json")
    except json.JSONDecodeError:
        return
    if settings.merged(current) == current:
        if record_convergence(root, plugins.published(root)):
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
