"""The hook init keeps in a repository's settings, run as Claude Code runs it:
its command, through `sh`, with a `claude` on PATH that answers as the CLI does
and logs what it was asked."""

import json
import os
import subprocess

import pytest

from claude_automata import settings

CLAUDE = """#!/bin/sh
echo "$PWD|$CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC|$*" >> "$CALLS"
case "$*" in
    "plugin marketplace add"*) [ -z "$OFFLINE" ] || { echo "cannot clone" >&2; exit 1; } ;;
    "plugin list --json --available") cat "$LISTING" ;;
    "plugin install $BROKEN@"*) echo "cannot install" >&2; exit 1 ;;
    "plugin install"*) echo "Installing plugin" ;;
esac
"""


@pytest.fixture
def session_start(tmp_path):
    """Start a session in a checkout with these settings, on a machine where
    `missing` is not installed for it: (the run, what claude was asked)."""
    (tmp_path / "bin").mkdir()
    claude = tmp_path / "bin" / "claude"
    claude.write_text(CLAUDE)
    claude.chmod(0o755)
    checkout = tmp_path / "a checkout"
    (checkout / ".claude").mkdir(parents=True)
    (checkout / "sub").mkdir()

    def start(current: dict, missing: list[str], **env: str):
        (checkout / ".claude" / "settings.json").write_text(
            json.dumps(current, indent="\t")
        )
        listing = {
            "installed": [
                {"id": f"{name}@claude-automata", "projectPath": "/another/clone"}
                for name in settings.plugin_names()
            ],
            "available": [
                *({"pluginId": f"{name}@claude-automata"} for name in missing),
                {"pluginId": "tx@elsewhere"},
            ],
        }
        (tmp_path / "listing.json").write_text(json.dumps(listing, indent=2))
        calls = tmp_path / "calls"
        calls.write_text("")
        [handler] = current["hooks"]["SessionStart"][0]["hooks"]
        run = subprocess.run(
            ["sh", "-c", handler["command"]],
            cwd=checkout / "sub",  # a resumed session may have moved
            env={
                "PATH": f"{tmp_path / 'bin'}{os.pathsep}/usr/bin{os.pathsep}/bin",
                "CLAUDE_PROJECT_DIR": str(checkout),
                "CALLS": str(calls),
                "LISTING": str(tmp_path / "listing.json"),
                **env,
            },
            capture_output=True,
            text=True,
            check=False,
        )
        asked = [line.split("|") for line in calls.read_text().splitlines()]
        assert all(
            (os.path.realpath(cwd), quiet) == (os.path.realpath(checkout), "1")
            for cwd, quiet, _ in asked
        )
        return run, [args for _, _, args in asked]

    return start


LOOK = [
    "plugin marketplace add clomia/claude-automata --scope project",
    "plugin list --json --available",
]


def install(name: str) -> str:
    return f"plugin install {name}@claude-automata --scope project"


def test_a_checkout_gets_exactly_what_its_settings_turn_on_and_it_lacks(session_start):
    """Nothing it has, nothing its host turned off, nothing the marketplace
    publishes that its settings do not name — an install of those would write
    the tracked settings."""
    names = settings.plugin_names()
    current = settings.merged({})
    run, asked = session_start(current, [*names, "newcomer"])
    assert (run.returncode, run.stdout, run.stderr) == (0, "", "")
    assert asked[:2] == LOOK and sorted(asked[2:]) == sorted(map(install, names))

    current["enabledPlugins"]["refine@claude-automata"] = False
    run, asked = session_start(current, ["refine", "tx"])
    assert run.returncode == 0 and asked == [*LOOK, install("tx")]

    run, asked = session_start(current, [])
    assert (run.returncode, run.stdout, asked) == (0, "", LOOK)


def test_what_cannot_be_installed_is_said_and_the_rest_goes_on(session_start):
    current = settings.merged({})
    run, asked = session_start(current, ["ploop", "tx"], OFFLINE="1")
    assert run.returncode != 0 and "cannot clone" in run.stderr
    assert asked == LOOK[:1]

    run, asked = session_start(current, ["ploop", "tx"], BROKEN="ploop")
    assert run.returncode != 0 and "cannot install" in run.stderr
    assert asked == [*LOOK, install("ploop"), install("tx")]


@pytest.mark.parametrize("name", ["CI", "CLAUDE_CODE_REMOTE"])
def test_a_machine_that_is_new_every_time_is_left_as_it_is(session_start, name):
    run, asked = session_start(settings.merged({}), ["tx"], **{name: "true"})
    assert (run.returncode, asked) == (0, [])
