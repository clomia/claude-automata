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

REGISTER = f"claude plugin marketplace add {MARKETPLACE_REPO}"
# Installs what this file turns on and this checkout lacks — the names on both
# lists.  Two choices keep it from moving anything that is already there.  With
# nonessential traffic off an install takes the catalog as the machine last saw
# it; refreshed, the catalog can leave another repository's older install unable
# to load.  And installing a plugin the file holds at `false` would turn it on
# there, in a tracked file.  CI and cloud sessions are new machines every time.
INSTALL = (
    '[ -n "$CI$CLAUDE_CODE_REMOTE" ] || { cd "$CLAUDE_PROJECT_DIR"'
    " && export CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1"
    f" && {REGISTER} --scope project >/dev/null"
    " && { claude plugin list --json --available | grep pluginId;"
    """ grep '": *true' .claude/settings.json; }"""
    f" | grep -oE '[a-z-]+@{MARKETPLACE}' | sort | uniq -d"
    " | xargs -rI{} claude plugin install {} --scope project >/dev/null; }"
)

# The hooks init keeps: (event, the words its own handler is known by, its group).
HOOKS = [
    (
        "SessionStart",
        REGISTER,
        {
            "matcher": "startup|resume",
            "hooks": [
                {
                    "type": "command",
                    "command": INSTALL,
                    "timeout": 120,
                    "statusMessage": "claude-automata: checking this checkout's plugins",
                }
            ],
        },
    )
]


def mapping(node: dict, key: str) -> dict:
    """The mapping under `key`, put there when there is none."""
    if not isinstance(node.get(key), dict):
        node[key] = {}
    return node[key]


def split(groups: object, mark: str) -> tuple[list[dict], list]:
    """An event's hook groups as (init's own handlers, each alone in its
    group; the host's groups without them).  A host may keep handlers of its
    own in init's group: those are the host's."""
    ours, theirs = [], []
    for group in groups if isinstance(groups, list) else []:
        handlers = group.get("hooks") if isinstance(group, dict) else None
        handlers = handlers if isinstance(handlers, list) else []
        own = [
            handler
            for handler in handlers
            if isinstance(handler, dict) and mark in str(handler.get("command"))
        ]
        ours += [{**group, "hooks": [handler]} for handler in own]
        if not own:
            theirs.append(group)
        elif rest := [handler for handler in handlers if handler not in own]:
            theirs.append({**group, "hooks": rest})
    return ours, theirs


def merged(current: dict) -> dict:
    """Return `current` with every requirement and hook applied and an ignored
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
            node = mapping(node, key)
        node[path[-1]] = copy.deepcopy(value)
    for event, mark, group in HOOKS:
        hooks = mapping(out, "hooks")
        ours, theirs = split(hooks.get(event), mark)
        if ours != [group]:
            hooks[event] = [*theirs, copy.deepcopy(group)]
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
