"""Settings — merge the claude-automata prerequisites into a Claude Code settings payload."""

import copy
import json
from importlib.resources import files
from pathlib import Path

MARKETPLACE = "claude-automata"
MARKETPLACE_REPO = "clomia/claude-automata"
# The Claude Code release the plugins run on, as their manifests state it
# (`engines`) — bound to them by the repository's tests.
CLAUDE_CODE_FLOOR = (2, 1, 334)

PREREQUISITES = {
    "autoMemoryEnabled": False,
    "autoCompactEnabled": True,
    "autoCompactWindow": 1_000_000,
    "model": "opus[1m]",
}

# Claude Code grants these modes only from user, managed, or command-line
# settings; from a repository's settings they are ignored and shadow the
# user's own mode — bypassPermissions drops the session to Manual, auto to the
# built-in default.  Autonomous runs check the mode themselves when they start.
IGNORED_MODES = ("bypassPermissions", "auto")


def manifest() -> dict:
    # The wheel carries the manifest via force-include; a source-tree run reads the repo copy.
    resource = files("claude_automata").joinpath("marketplace.json")
    if resource.is_file():
        return json.loads(resource.read_text())
    repo_copy = Path(__file__).parents[1] / ".claude-plugin" / "marketplace.json"
    return json.loads(repo_copy.read_text())


def plugin_names() -> list[str]:
    return [plugin["name"] for plugin in manifest()["plugins"]]


def requirements() -> list[tuple[tuple[str, ...], object]]:
    """What init writes, as (path of keys, value) pairs — the one statement of
    it: `merged` applies these, and the machine's record of a convergence
    carries them as data, so the plugin that reads the record can hold any
    checkout's settings against what this init writes."""
    return [
        *(((key,), value) for key, value in PREREQUISITES.items()),
        (("env", "CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH"), "5"),
        (
            ("extraKnownMarketplaces", MARKETPLACE, "source"),
            {"source": "github", "repo": MARKETPLACE_REPO},
        ),
        *(
            (("enabledPlugins", f"{name}@{MARKETPLACE}"), True)
            for name in plugin_names()
        ),
    ]


# What init removes: (path of keys, the values it does not leave there).
REFUSED = [(("permissions", "defaultMode"), IGNORED_MODES)]


def merged(current: dict) -> dict:
    """Return `current` with every requirement applied and an ignored
    permission mode removed; unrelated keys survive — beside a required key
    too: of its marketplace entry init owns the `source` alone, and a host's
    own keys there (its `autoUpdate`) stay."""
    out = copy.deepcopy(current)
    permissions = out.get("permissions")
    if (
        isinstance(permissions, dict)
        and permissions.get("defaultMode") in IGNORED_MODES
    ):
        del permissions["defaultMode"]
        if not permissions:
            del out["permissions"]
    for path, value in requirements():
        node = out
        for key in path[:-1]:
            if not isinstance(node.get(key), dict):
                node[key] = {}
            node = node[key]
        node[path[-1]] = copy.deepcopy(value)
    return out


def adopted(current: dict) -> bool:
    """True iff these settings enable a plugin of the marketplace."""
    enabled = current.get("enabledPlugins")
    return isinstance(enabled, dict) and any(
        on and str(key).endswith(f"@{MARKETPLACE}") for key, on in enabled.items()
    )


def overridden(local: dict) -> list[str]:
    """Prerequisite keys a higher-precedence settings.local.json forces away from init's values."""
    return [
        key
        for key, value in PREREQUISITES.items()
        if key in local and local[key] != value
    ]
