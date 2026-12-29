import copy
import json
from pathlib import Path

from claude_automata import settings

REPO_MANIFEST = json.loads(
    (Path(__file__).parents[1] / ".claude-plugin" / "marketplace.json").read_text()
)


def test_fresh_merge_carries_all_prerequisites():
    out = settings.merged({})
    assert out["autoMemoryEnabled"] is False
    assert out["autoCompactEnabled"] is True
    assert out["autoCompactWindow"] == 1_000_000
    assert out["idleCompaction"] is False
    assert out["env"]["CLAUDE_CODE_RETRY_WATCHDOG"] == "1"
    assert out["model"] == "opus[1m]"
    assert "permissions" not in out  # init writes no permission mode
    assert out["env"]["CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH"] == "5"
    assert out["extraKnownMarketplaces"]["claude-automata"] == {
        "source": {"source": "github", "repo": "clomia/claude-automata"}
    }
    assert out["enabledPlugins"] == {
        f"{name}@claude-automata": True
        for name in ("ploop", "refine", "tx", "version-up")
    }  # `principles` is held off by the marketplace: the repository's to turn on
    chosen = {"principles@claude-automata": True}
    kept = settings.merged({"enabledPlugins": chosen})["enabledPlugins"]
    assert chosen.items() <= kept.items()


def test_a_key_that_changes_nothing_stays_as_it_is():
    """`alwaysThinkingEnabled: true` is the default: init neither writes it nor
    moves a value that is there."""
    assert "alwaysThinkingEnabled" not in settings.merged({})
    for chosen in (True, False):
        out = settings.merged({"alwaysThinkingEnabled": chosen})
        assert out["alwaysThinkingEnabled"] is chosen


def test_existing_settings_survive():
    current = {
        "statusLine": {"type": "command", "command": "x"},
        "permissions": {"allow": ["Bash(ls)"]},
        "env": {"HTTP_PROXY": "http://proxy"},
        "enabledPlugins": {"foreign@other": True},
        "extraKnownMarketplaces": {
            "other": {"source": {"source": "github", "repo": "a/b"}}
        },
    }
    snapshot = copy.deepcopy(current)
    out = settings.merged(current)
    assert current == snapshot  # input is not mutated
    assert out["statusLine"] == {"type": "command", "command": "x"}
    assert out["permissions"] == {"allow": ["Bash(ls)"]}
    assert out["env"]["HTTP_PROXY"] == "http://proxy"  # existing env key survives
    assert out["env"]["CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH"] == "5"
    assert out["enabledPlugins"]["foreign@other"] is True
    assert out["extraKnownMarketplaces"]["other"] == {
        "source": {"source": "github", "repo": "a/b"}
    }


def test_ignored_mode_is_removed_other_modes_kept():
    """A repository's bypassPermissions/auto is ignored by Claude Code and shadows
    the user's mode — the value earlier inits wrote converges away; a mode the
    repository may legitimately pin stays."""
    stale = {"permissions": {"defaultMode": "bypassPermissions", "deny": ["X"]}}
    assert settings.merged(stale)["permissions"] == {"deny": ["X"]}
    assert "permissions" not in settings.merged(
        {"permissions": {"defaultMode": "auto"}}
    )
    assert settings.merged({"permissions": {"defaultMode": "plan"}})["permissions"] == {
        "defaultMode": "plan"
    }


def test_rerun_converges():
    once = settings.merged({})
    assert settings.merged(once) == once


def test_of_the_hooks_init_owns_its_one_handler():
    """A list has no key to own, so init knows its handler by what it says.
    The host's own stay, in whatever group they sit — init's included — and
    the form an earlier init wrote gives way to this one."""
    [(event, mark, group)] = settings.HOOKS
    mine = {"type": "command", "command": "./mine.sh"}
    earlier = {"type": "command", "command": f"{mark} && something else"}
    host = {
        "Stop": [{"hooks": [mine]}],
        event: [
            {"matcher": "compact", "hooks": [{"type": "mcp_tool", "tool": "t"}]},
            {"matcher": "startup", "hooks": [earlier, mine]},
            {"hooks": [earlier]},
        ],
    }
    out = settings.merged({"hooks": host})
    assert out["hooks"] == {
        "Stop": host["Stop"],
        event: [host[event][0], {"matcher": "startup", "hooks": [mine]}, group],
    }
    # a handler the host added to init's group leaves nothing to write
    shared = {**group, "hooks": [mine, *group["hooks"]]}
    settled = settings.merged({"hooks": {event: [shared]}})
    assert settled["hooks"][event] == [shared]


def test_overridden_flags_conflicting_local_settings():
    assert settings.overridden({}) == []
    assert settings.overridden({"model": "opus[1m]"}) == []
    assert settings.overridden({"model": "sonnet", "autoMemoryEnabled": False}) == [
        "model"
    ]
    assert settings.overridden({"permissions": {"defaultMode": "plan"}}) == []


def test_the_manifest_names_what_it_stopped_publishing():
    """A plugin renamed away is recorded in the manifest's `renames`, which is
    what makes Claude Code drop it from settings and switch it off on every
    machine: no name vanishes from `plugins` without a line there."""
    renames = REPO_MANIFEST.get("renames", {})
    assert renames.get("version-up-alert", "absent") is None
    published = {plugin["name"] for plugin in REPO_MANIFEST["plugins"]}
    assert not published & set(renames)
    assert all(target is None or target in published for target in renames.values())


def test_the_marketplace_entrys_other_keys_are_the_hosts():
    """init owns the entry's `source` alone: what a host set beside it — its
    own choice to follow the marketplace by itself — survives, and a `source`
    that points elsewhere is brought back."""
    theirs = {"source": {"source": "git", "url": "x"}, "autoUpdate": True}
    out = settings.merged({"extraKnownMarketplaces": {"claude-automata": theirs}})
    assert out["extraKnownMarketplaces"]["claude-automata"] == {
        "source": {"source": "github", "repo": "clomia/claude-automata"},
        "autoUpdate": True,
    }
    assert settings.merged(out) == out
