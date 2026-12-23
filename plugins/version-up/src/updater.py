"""Marketplace-wide version watch — one SessionStart notice for every claude-automata plugin.

Installed as a dependency of every plugin in the marketplace, so a single hook
watches them all.  Installed versions come from the documented CLI
(`claude plugin list --json`), scoped to the plugins this session actually
loaded — user scope plus the current project — and read fresh on every fire so
the notice clears the moment the installation is brought up to date.  A stale
copy pinned in an unrelated project never leaks into this session's notice.
Published versions come from the plugin manifests on the repository's main
branch, fetched under a 6-hour cooldown.

Two things can be behind.  The plugins themselves, when a newer release is
published.  And what they expect of the machine and the repository — tools,
settings, seeded files, the shape of the specs — which a plugin update leaves
where it was.  The CLI records what a machine converged to — the plugin
versions, and what `init` writes into a repository's settings, as data.  A
session running a plugin newer than that record, or sitting in a checkout
whose settings do not hold what the record names, has yet to follow.  The
record is the machine's and the settings are the checkout's own, so a fresh
clone or a linked worktree of a converged repository starts in silence — in a
clone this plugin is there to judge at all because a hook in those settings
installs what a checkout lacks.  That second thing is a repository's only if it
adopted claude-automata — its own settings enable one of the plugins.  A
session anywhere else carries them from the machine's scope and has nothing to
converge: telling it otherwise would talk every repository on the machine into
an installation.

Either way the answer is one piece of work, and it is the agent's: `init`
updates the plugins, the tools and the settings, and INSTALL.md defines the
state to reach — or, where the repository never adopted the plugins, `update`
brings the machine up and leaves the repository alone.  So the notice names
one command for the person (`/version-up:update`), and the same start tells
the agent in words — a person who never reads a status line, or reads another
language, hears it from the agent and only has to agree.  Nothing is changed
without that word: a session start that rewrote plugins and tools would
change a running environment from under its operator, and an unattended run
is told to leave it.  The command's instruction rides its expansion, as
context, because a skill body comes back after every compaction.

The notice re-emits on every fire (startup, resume, clear) until the
installation is current; only the fetch is cooled.  `compact` is deliberately
excluded from the matcher: long-running loops compact often and would spam it.

Fails silently on every error path — missing env, network, CLI, parse — to
guarantee session startup is never delayed or disrupted.

State: ${CLAUDE_PLUGIN_DATA}/update_cache.json, written atomically.
"""

import json
import os
import subprocess
import sys
import time
import urllib.request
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
    """GET a JSON document; None on any network or parse failure."""
    request = urllib.request.Request(url, headers={"User-Agent": "version-up"})
    try:
        with urllib.request.urlopen(request, timeout=HTTP_TIMEOUT) as response:
            return json.loads(response.read())
    except OSError, json.JSONDecodeError:
        return None


def fetch_remote_versions() -> dict[str, str] | None:
    """Published versions from the marketplace listing on the repository's main branch.

    None when the listing itself is unreachable (the caller keeps its previous
    snapshot); a plugin whose manifest fails to load or parse is skipped.
    """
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


def is_here(candidate: object, project_dir: str | None) -> bool:
    """Whether candidate names this session's project — realpath-normalized, so
    a project opened through a symlink still matches its install record."""
    if not isinstance(candidate, str) or not project_dir:
        return False
    return os.path.realpath(candidate) == os.path.realpath(project_dir)


def session_plugins(project_dir: str | None) -> list[dict]:
    """This marketplace's plugins active in the current session, as the CLI
    lists them.

    `claude plugin list --json` reports every install on the machine; only the
    machine-wide scopes (user, managed) and the entries pinned to project_dir
    belong to this session — an unrelated project's stale copy is ignored so
    updating here can clear the notice.  [] on any failure.
    """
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
            or is_here(plugin.get("projectPath"), project_dir)
        )
    ]


def versions_of(plugins: list[dict]) -> dict[str, str]:
    """name → version; a plugin present at several of the session's scopes
    keeps its oldest."""
    versions: dict[str, str] = {}
    for plugin in plugins:
        name, version = plugin["id"].rpartition("@")[0], plugin.get("version")
        if not isinstance(version, str):
            continue
        if name not in versions or is_newer(versions[name], version):
            versions[name] = version
    return versions


def repository(project_dir: str | None) -> str | None:
    """The root of the repository this session sits in — where its settings
    are — or None outside one."""
    if not project_dir:
        return None
    try:
        result = subprocess.run(
            ["git", "-C", project_dir, "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            timeout=CLI_TIMEOUT,
            check=False,
        )
    except OSError, subprocess.TimeoutExpired:
        return None
    root = result.stdout.strip()
    return os.path.realpath(root) if result.returncode == 0 and root else None


def adopted(root: str) -> bool:
    """True iff the repository took claude-automata in: its own settings
    enable a plugin of the marketplace — what `init` writes, and what an
    install at project or local scope writes.  Plugins that reach the session
    from the user's scope alone are the machine's, not the repository's."""
    for name in ("settings.json", "settings.local.json"):
        enabled = load_cache(Path(root) / ".claude" / name).get("enabledPlugins")
        if isinstance(enabled, dict) and any(
            on and str(key).endswith(f"@{MARKETPLACE}") for key, on in enabled.items()
        ):
            return True
    return False


ABSENT = object()


def at(settings: object, path: list) -> object:
    """The value at a path of keys, or ABSENT."""
    for key in path:
        if not isinstance(settings, dict) or key not in settings:
            return ABSENT
        settings = settings[key]
    return settings


def handlers(settings: dict, event: str, mark: str) -> list[dict]:
    """The event's hook handlers that carry the mark, each alone in its group."""
    groups = at(settings, ["hooks", event])
    return [
        {**group, "hooks": [handler]}
        for group in (groups if isinstance(groups, list) else [])
        for handler in group["hooks"]
        if mark in str(handler.get("command"))
    ]


def satisfies(settings: dict, requires: list, refuses: list, hooks: list) -> bool:
    """True iff init would leave these settings as they are: every required
    path holds its value, no refused value stands, and of each event's hooks
    the marked one is the record's — all as the record states them.  What
    cannot be read as that satisfies nothing."""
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
    """True iff this session has yet to be followed: it runs a plugin newer
    than the version this machine last converged at — or one the record does
    not hold — or its repository's settings are not what that convergence
    writes.  No record reads as never converged."""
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
    """Dotted numeric version; raises ValueError on non-numeric parts."""
    return tuple(int(part) for part in v.split("."))


def is_newer(a: str, b: str) -> bool:
    """Strict a > b; False on any parse failure."""
    try:
        return parse_version(a) > parse_version(b)
    except ValueError:
        return False


def outdated(remote: dict[str, str], local: dict[str, str]) -> list[str]:
    """One `name local > remote` row per installed plugin with a newer release."""
    return [
        f"{name} {local[name]} > {remote[name]}"
        for name in sorted(local)
        if name in remote and is_newer(remote[name], local[name])
    ]


def bracketed(rows: list[str]) -> str:
    return " ".join(f"[{row}]" for row in rows)


def build_message(rows: list[str]) -> str:
    """The person's line.  One command whatever is behind: the plugins (rows)
    or only what they expect of this repository."""
    name = MARKETPLACE.capitalize()
    behind = (
        f"can now be updated. {bracketed(rows)}"
        if rows
        else f"is behind: {UNCONVERGED}"
    )
    return f"{name} {behind} — /{UPDATE_COMMAND}"


def build_context(rows: list[str], here: bool) -> str:
    """The agent's words for the same fact.  The person was shown one line and
    may not have read it, so the agent says it once — and does the work once
    they agree.  An unattended run has nobody to agree."""
    what = f"newer plugins are published ({bracketed(rows)})" if rows else UNCONVERGED
    return (
        f"claude-automata is behind on this machine: {what}.\n"
        "Bringing it up to date is yours to do once the user agrees. They were"
        " shown a one-line notice and may not have read it: tell them once, in"
        " their language.\n" + work(here) + "In an unattended run nobody can"
        " agree: leave it, and say so in your report.\n"
    )


def load_cache(cache_file: Path) -> dict:
    """The update cache; {} on any failure."""
    try:
        cache = json.loads(cache_file.read_text())
    except OSError, json.JSONDecodeError:
        return {}
    return cache if isinstance(cache, dict) else {}


def save_cache(cache_file: Path, payload: dict) -> None:
    """Atomic write via tempfile + rename to survive concurrent sessions."""
    tmp = cache_file.parent / (cache_file.name + ".tmp")
    try:
        tmp.write_text(json.dumps(payload))
        tmp.replace(cache_file)
    except OSError:
        tmp.unlink(missing_ok=True)


def cooldown_elapsed(cache: dict, now: float) -> bool:
    """Whether a fresh remote fetch is due (malformed or time-warped ts counts as due)."""
    last_check = cache.get("last_check_ts")
    if not isinstance(last_check, (int, float)) or isinstance(last_check, bool):
        return True
    return not 0 <= now - last_check < COOLDOWN_SECONDS


def read_event() -> dict:
    """SessionStart payload on stdin; {} on any failure."""
    try:
        event = json.loads(sys.stdin.read())
    except OSError, json.JSONDecodeError:
        return {}
    return event if isinstance(event, dict) else {}


def session_project(event: dict) -> str | None:
    """The project this session belongs to — hooks get CLAUDE_PROJECT_DIR; the
    payload's cwd is the fallback.  None when neither is set."""
    for value in (os.environ.get("CLAUDE_PROJECT_DIR"), event.get("cwd")):
        if isinstance(value, str) and value:
            return value
    return None


def check_for_update() -> None:
    """SessionStart hook entry point."""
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
    """UserPromptExpansion hook (matcher: version-up:update): hand the main
    agent the work a person called for."""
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
