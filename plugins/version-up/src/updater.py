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
where it was: `init` records when it last converged a repository on this
machine, and a plugin changed after that record (or no record) says the
repository has yet to follow.

Either way the answer is one piece of work, and it is the agent's: `init`
updates the plugins, the tools and the settings, and INSTALL.md defines the
state to reach.  So the notice names one command for the person
(`/version-up:update`), and the same start tells the agent in words — a person
who never reads a status line, or reads another language, hears it from the
agent and only has to agree.  Nothing is changed without that word: a session
start that rewrote plugins and tools would change a running environment from
under its operator, and an unattended run is told to leave it.  The command's
instruction rides its expansion, as context, because a skill body comes back
after every compaction.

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
from datetime import datetime
from pathlib import Path

MARKETPLACE = "claude-automata"
RAW_ROOT = "https://raw.githubusercontent.com/clomia/claude-automata/main"
COOLDOWN_SECONDS = 6 * 60 * 60
HTTP_TIMEOUT = 3.0
CLI_TIMEOUT = 10.0
CACHE_FILENAME = "update_cache.json"
# Where `claude-automata init` records each repository it converged on this
# machine (claude_automata/cli.py) — bound to it by the repository's tests.
CONVERGED = Path.home() / ".local" / "share" / "claude-automata" / "converged.json"
INSTALL_DOC = "https://github.com/clomia/claude-automata/blob/main/INSTALL.md"
UPDATE_COMMAND = "version-up:update"
UNCONVERGED = "its plugins changed since this repository last converged"
# The work itself, worded once: the command a person types hands it over as
# asked for, the session start as waiting for the user's word.
WORK = (
    "`uvx claude-automata@latest init` does the mechanical part — it updates the"
    " plugins on this machine, the tools and this repository's settings — and"
    " its output says what is left. INSTALL.md defines the state to reach and"
    f" is written to be re-read: {INSTALL_DOC}\n"
    "Make every line of it hold again, by the oracles it names. It ends with a"
    " restart of Claude Code, which is the user's: report what changed and what"
    " is left for them.\n"
)
UPDATE_DIRECTIVE = (
    "The user asked to bring claude-automata up to date here — this repository"
    " and this machine.\n" + WORK
)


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


def moment(value: object) -> datetime | None:
    """An ISO 8601 instant with its offset, or None."""
    try:
        parsed = datetime.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None
    return parsed if parsed and parsed.tzinfo else None


def repository(project_dir: str | None) -> str | None:
    """The key `init` records a convergence under: the repository's root."""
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


def unconverged(plugins: list[dict], project_dir: str | None) -> bool:
    """True iff a plugin of this session changed after `init` last converged
    this repository on this machine — or it never did.  Whatever cannot be
    read as that says nothing: an unknown never raises the notice."""
    changes = [at for plugin in plugins if (at := moment(plugin.get("lastUpdated")))]
    root = repository(project_dir)
    if not changes or root is None:
        return False
    converged = moment(load_cache(CONVERGED).get(root))
    return converged is None or converged < max(changes)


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


def build_context(rows: list[str]) -> str:
    """The agent's words for the same fact.  The person was shown one line and
    may not have read it, so the agent says it once — and does the work once
    they agree.  An unattended run has nobody to agree."""
    what = f"newer plugins are published ({bracketed(rows)})" if rows else UNCONVERGED
    return (
        f"claude-automata is behind on this machine: {what}.\n"
        "Bringing it up to date is yours to do once the user agrees. They were"
        " shown a one-line notice and may not have read it: tell them once, in"
        " their language.\n" + WORK + "In an unattended run nobody can agree:"
        " leave it, and say so in your report.\n"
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
    rows = outdated(remote, versions_of(plugins))
    if not rows and not unconverged(plugins, project):
        return
    sys.stdout.write(
        json.dumps(
            {
                "systemMessage": build_message(rows),
                "hookSpecificOutput": {
                    "hookEventName": "SessionStart",
                    "additionalContext": build_context(rows),
                },
            }
        )
    )


def update_command() -> None:
    """UserPromptExpansion hook (matcher: version-up:update): hand the main
    agent the work a person called for."""
    if read_event().get("command_name") != UPDATE_COMMAND:
        return
    sys.stdout.write(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "UserPromptExpansion",
                    "additionalContext": UPDATE_DIRECTIVE,
                }
            }
        )
    )
