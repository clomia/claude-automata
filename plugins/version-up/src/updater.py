"""Say at the session's start what is behind: a plugin older than its release, or a
machine or repository that has not followed the plugins (the record `init` and
`update` leave, held against this checkout's settings).

The person gets one line and the agent the same in words. Nothing is changed without
a person's word. A repository that never adopted the kit has nothing to follow. Every
failure is silent."""

import json
import os
import subprocess
import sys
import time
import urllib.request
from functools import cache
from pathlib import Path

MARKETPLACE = "claude-automata"
RAW_ROOT = "https://raw.githubusercontent.com/clomia/claude-automata/main"
COOLDOWN_SECONDS = 6 * 60 * 60
HTTP_TIMEOUT = 3.0
CLI_TIMEOUT = 10.0
CACHE_FILENAME = "update_cache.json"
# Where the claude-automata CLI records what this machine converged to
# (claude_automata/cli.py) — bound to it by the repository's tests.
CONVERGED = Path.home() / ".local" / "share" / "claude-automata" / "converged.json"
INSTALL_DOC = "https://github.com/clomia/claude-automata/blob/main/INSTALL.md"
UPDATE_COMMAND = "version-up:update"
UNCONVERGED = "this machine or this repository has yet to follow its plugins"
# The work itself, worded once for each of two places a session can sit in.
# A repository that adopted claude-automata converges whole; one that did not
# — the plugins reach the session from the machine's own scope — has nothing
# to converge, and only the machine is brought up.
WORK_HERE = (
    "`uvx claude-automata@latest init` does the mechanical part — it updates the"
    " plugins on this machine, the tools and this repository's settings — and"
    " its output says what is left. INSTALL.md defines the state to reach and"
    f" is written to be re-read: {INSTALL_DOC}\n"
    "Make every line of it hold again, by the oracles it names."
)
WORK_MACHINE = (
    "`uvx claude-automata@latest update` does it: it updates the plugins on"
    " this machine and the tools they expect, and its output says what is left."
    " This place has not adopted claude-automata — no settings of its own"
    " enable the plugins — and stays as it is."
)
CLOSING = (
    " It ends with a restart of Claude Code, which is the user's: report what"
    " changed and what is left for them.\n"
)


def work(here: bool) -> str:
    return (WORK_HERE if here else WORK_MACHINE) + CLOSING


def http_json(url: str) -> object | None:
    request = urllib.request.Request(url, headers={"User-Agent": "version-up"})
    try:
        with urllib.request.urlopen(request, timeout=HTTP_TIMEOUT) as response:
            return json.loads(response.read())
    except OSError, json.JSONDecodeError:
        return None


def fetch_remote_versions() -> dict[str, str] | None:
    """None when the listing cannot be reached; a manifest that cannot be read is
    skipped."""
    listing = http_json(f"{RAW_ROOT}/.claude-plugin/marketplace.json")
    if not isinstance(listing, dict):
        return None
    entries = listing.get("plugins")
    versions: dict[str, str] = {}
    for entry in entries if isinstance(entries, list) else []:
        if not isinstance(entry, dict):
            continue
        name, source = entry.get("name"), entry.get("source")
        if not isinstance(name, str) or not isinstance(source, str):
            continue
        manifest = http_json(
            f"{RAW_ROOT}/{source.removeprefix('./')}/.claude-plugin/plugin.json"
        )
        if isinstance(manifest, dict) and isinstance(manifest.get("version"), str):
            versions[name] = manifest["version"]
    return versions


def git_path(directory: str, question: str) -> str | None:
    """None outside a repository."""
    try:
        result = subprocess.run(
            ["git", "-C", directory, "rev-parse", "--path-format=absolute", question],
            capture_output=True,
            text=True,
            timeout=CLI_TIMEOUT,
            check=False,
        )
    except OSError, subprocess.TimeoutExpired:
        return None
    path = result.stdout.strip()
    return os.path.realpath(path) if result.returncode == 0 and path else None


@cache
def holder(directory: str) -> str:
    """Whom an install made there reaches: the whole repository, its worktrees too, also
    once the folder is gone. Outside a repository, that folder."""
    there = Path(directory)
    while not there.is_dir() and there != there.parent:
        there = there.parent
    return git_path(str(there), "--git-common-dir") or os.path.realpath(directory)


def session_plugins(project_dir: str | None) -> list[dict]:
    """Every install that reaches the session, in the order Claude Code lists them."""
    try:
        result = subprocess.run(
            ["claude", "plugin", "list", "--json"],
            capture_output=True,
            text=True,
            timeout=CLI_TIMEOUT,
            check=False,
        )
        plugins = json.loads(result.stdout) if result.returncode == 0 else None
    except OSError, subprocess.TimeoutExpired, json.JSONDecodeError:
        return []
    return [
        plugin
        for plugin in (plugins if isinstance(plugins, list) else [])
        if isinstance(plugin, dict)
        and plugin.get("enabled", True)
        and isinstance(plugin.get("id"), str)
        and plugin["id"].rpartition("@")[2] == MARKETPLACE
        and (
            plugin.get("scope") in ("user", "managed")
            or (
                project_dir
                and isinstance(plugin.get("projectPath"), str)
                and holder(plugin["projectPath"]) == holder(project_dir)
            )
        )
    ]


def versions_of(plugins: list[dict]) -> dict[str, str]:
    """What runs: of several installs, Claude Code loads the first it lists
    (docs/research/install-that-loads-2026.md)."""
    versions: dict[str, str] = {}
    for plugin in plugins:
        if isinstance(version := plugin.get("version"), str):
            versions.setdefault(plugin["id"].rpartition("@")[0], version)
    return versions


def repository(project_dir: str | None) -> str | None:
    return git_path(project_dir, "--show-toplevel") if project_dir else None


def adopted(root: str) -> bool:
    """By its own settings: what reaches the session from the user's scope is the
    machine's."""
    for name in ("settings.json", "settings.local.json"):
        enabled = load_cache(Path(root) / ".claude" / name).get("enabledPlugins")
        if isinstance(enabled, dict) and any(
            on and str(key).endswith(f"@{MARKETPLACE}") for key, on in enabled.items()
        ):
            return True
    return False


ABSENT = object()


def at(settings: object, path: list) -> object:
    for key in path:
        if not isinstance(settings, dict) or key not in settings:
            return ABSENT
        settings = settings[key]
    return settings


def handlers(settings: dict, event: str, mark: str) -> list[dict]:
    groups = at(settings, ["hooks", event])
    return [
        {**group, "hooks": [handler]}
        for group in (groups if isinstance(groups, list) else [])
        for handler in group.get("hooks") or []
        if mark in str(handler.get("command"))
    ]


def satisfies(settings: dict, requires: list, refuses: list, hooks: list) -> bool:
    """Whether init would leave these settings as they are."""
    try:
        return (
            all(at(settings, path) == value for path, value in requires)
            and not any(at(settings, path) in values for path, values in refuses)
            and all(
                handlers(settings, event, mark) == [group]
                for event, mark, group in hooks
            )
        )
    except TypeError, ValueError, KeyError, AttributeError:
        return False


def unconverged(versions: dict[str, str], settings: dict) -> bool:
    record = load_cache(CONVERGED)
    known, requires, refuses, hooks = (
        record.get(key) for key in ("versions", "requires", "refuses", "hooks")
    )
    if not (
        isinstance(known, dict)
        and isinstance(requires, list)
        and isinstance(refuses, list)
        and isinstance(hooks, list)
    ):
        return bool(versions)
    if any(
        not isinstance(known.get(name), str) or is_newer(version, known[name])
        for name, version in versions.items()
    ):
        return True
    return not satisfies(settings, requires, refuses, hooks)


def parse_version(v: str) -> tuple[int, ...]:
    return tuple(int(part) for part in v.split("."))


def is_newer(a: str, b: str) -> bool:
    try:
        return parse_version(a) > parse_version(b)
    except ValueError:
        return False


def outdated(remote: dict[str, str], local: dict[str, str]) -> list[str]:
    return [
        f"{name} {local[name]} > {remote[name]}"
        for name in sorted(local)
        if name in remote and is_newer(remote[name], local[name])
    ]


def bracketed(rows: list[str]) -> str:
    return " ".join(f"[{row}]" for row in rows)


def build_message(rows: list[str]) -> str:
    name = MARKETPLACE.capitalize()
    behind = (
        f"can now be updated. {bracketed(rows)}"
        if rows
        else f"is behind: {UNCONVERGED}"
    )
    return f"{name} {behind} — /{UPDATE_COMMAND}"


def build_context(rows: list[str], here: bool) -> str:
    what = f"newer plugins are published ({bracketed(rows)})" if rows else UNCONVERGED
    return (
        f"claude-automata is behind on this machine: {what}.\n"
        "Bringing it up to date is yours to do once the user agrees. They were"
        " shown a one-line notice and may not have read it: tell them once, in"
        " their language.\n" + work(here) + "In an unattended run nobody can"
        " agree: leave it, and say so in your report.\n"
    )


def load_cache(cache_file: Path) -> dict:
    try:
        cache = json.loads(cache_file.read_text())
    except OSError, json.JSONDecodeError:
        return {}
    return cache if isinstance(cache, dict) else {}


def save_cache(cache_file: Path, payload: dict) -> None:
    """Sessions start side by side."""
    tmp = cache_file.parent / (cache_file.name + ".tmp")
    try:
        tmp.write_text(json.dumps(payload))
        tmp.replace(cache_file)
    except OSError:
        tmp.unlink(missing_ok=True)


def cooldown_elapsed(cache: dict, now: float) -> bool:
    last_check = cache.get("last_check_ts")
    if not isinstance(last_check, (int, float)) or isinstance(last_check, bool):
        return True
    return not 0 <= now - last_check < COOLDOWN_SECONDS


def read_event() -> dict:
    try:
        event = json.loads(sys.stdin.read())
    except OSError, json.JSONDecodeError:
        return {}
    return event if isinstance(event, dict) else {}


def session_project(event: dict) -> str | None:
    for value in (os.environ.get("CLAUDE_PROJECT_DIR"), event.get("cwd")):
        if isinstance(value, str) and value:
            return value
    return None


def check_for_update() -> None:
    event = read_event()

    data_dir = os.environ.get("CLAUDE_PLUGIN_DATA")
    if not data_dir:
        return
    cache_file = Path(data_dir) / CACHE_FILENAME
    try:
        cache_file.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        return

    cache = load_cache(cache_file)
    remote = cache.get("remote_versions")
    remote = remote if isinstance(remote, dict) else {}

    now = time.time()
    if cooldown_elapsed(cache, now):
        # Claim the window before the slow work: even a killed hook leaves the
        # throttle in place, so a hanging network cannot stall session starts
        # back to back.
        save_cache(cache_file, {"last_check_ts": now, "remote_versions": remote})
        fetched = fetch_remote_versions()
        if fetched is not None:
            remote = fetched
            save_cache(cache_file, {"last_check_ts": now, "remote_versions": remote})

    project = session_project(event)
    plugins = session_plugins(project)
    versions = versions_of(plugins)
    rows = outdated(remote, versions)
    root = repository(project)
    here = root is not None and adopted(root)
    if not rows and not (
        here
        and unconverged(versions, load_cache(Path(root) / ".claude" / "settings.json"))
    ):
        return
    sys.stdout.write(
        json.dumps(
            {
                "systemMessage": build_message(rows),
                "hookSpecificOutput": {
                    "hookEventName": "SessionStart",
                    "additionalContext": build_context(rows, here),
                },
            }
        )
    )


def update_command() -> None:
    event = read_event()
    if event.get("command_name") != UPDATE_COMMAND:
        return
    root = repository(session_project(event))
    here = root is not None and adopted(root)
    asked = (
        "The user asked to bring claude-automata up to date here — this"
        " repository and this machine.\n"
        if here
        else "The user asked to bring claude-automata up to date on this machine.\n"
    )
    sys.stdout.write(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "UserPromptExpansion",
                    "additionalContext": asked + work(here),
                }
            }
        )
    )
