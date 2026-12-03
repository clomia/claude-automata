"""Cross-plugin runtime invariants — the plugin install cache is execute-only.

Every bin runner must be hermetic: launched from a pristine copy of the plugin
(as Claude Code launches it from the cache), with no CLAUDE_* variable in the
environment, a hostile PYTHONPATH, and a cwd holding a decoy `src` package,
the plugin's own entry must run, the decoy must never be reached, and the
plugin tree must be byte-for-byte untouched afterwards.  And no plugin may
require an install step — no dependencies, no `uv sync`, no `uv run --project`
anywhere in the tree.
"""

import json
import os
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent

CASES = {
    "ploop": (
        "bin/ploop-hook",
        lambda tmp: ["docent", "--data-dir", str(tmp), "--project-dir", str(tmp)],
        "No loops",
    ),
    "refine": (
        "bin/refine-hook",
        lambda tmp: ["bootstrap", "__probe__"],
        "usage: bootstrap",
    ),
    "tx": ("bin/tx-hook", lambda tmp: ["base"], "origin"),
    "version-up": (
        "bin/version-up-hook",
        lambda tmp: ["update-check"],
        "",
    ),
}


@pytest.mark.parametrize("plugin", sorted(CASES))
def test_runner_is_hermetic(plugin, tmp_path):
    runner, args, marker = CASES[plugin]
    plugin_copy = tmp_path / "cache-copy"
    shutil.copytree(
        REPO / "plugins" / plugin,
        plugin_copy,
        ignore=shutil.ignore_patterns(
            ".venv", ".pytest_cache", ".ruff_cache", "__pycache__"
        ),
    )
    decoy = tmp_path / "src"
    decoy.mkdir()
    (decoy / "__init__.py").write_text("")
    (decoy / "__main__.py").write_text("print('DECOY'); raise SystemExit(7)\n")

    env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}
    env["PYTHONPATH"] = str(tmp_path)

    def tree():
        return sorted(p.relative_to(plugin_copy) for p in plugin_copy.rglob("*"))

    before = tree()
    result = subprocess.run(
        [str(plugin_copy / runner), *args(tmp_path)],
        cwd=tmp_path,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )

    output = result.stdout + result.stderr
    assert "DECOY" not in output, output
    if marker:
        assert marker in output, output
    else:
        assert result.returncode == 0 and result.stdout == "", output
    assert tree() == before, "runner wrote into the plugin tree"


def test_runners_ask_uv_for_the_python_init_provisions():
    """Enforcement and provisioning ask for one interpreter: what each runner
    hands uv is what init looks at and installs."""
    from claude_automata import provision

    for plugin, (runner, _, _) in CASES.items():
        text = (REPO / "plugins" / plugin / runner).read_text()
        assert f'uv run --no-project --python "{provision.PYTHON_REQUEST}"' in text
        assert f"uv python install {provision.PYTHON_FLOOR}" in text


def test_plugins_carry_no_install_step():
    tracked = subprocess.run(
        ["git", "-C", str(REPO), "ls-files", "plugins"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    for name in tracked:
        text = (REPO / name).read_text(errors="ignore")
        assert "uv sync" not in text, name
        assert "uv run --project" not in text, name
    for pyproject in sorted(REPO.glob("plugins/*/pyproject.toml")):
        project = tomllib.loads(pyproject.read_text())["project"]
        assert project["dependencies"] == [], pyproject


def test_plugins_state_one_claude_code_range():
    """The marketplace follows the latest Claude Code and nothing older: every
    manifest states the same range, so a client either loads a release whole or
    stays on the one before it."""
    manifests = sorted(REPO.glob("plugins/*/.claude-plugin/plugin.json"))
    ranges = {
        json.loads(path.read_text()).get("engines", {}).get("claude-code")
        for path in manifests
    }
    assert len(manifests) == 4 and len(ranges) == 1 and None not in ranges

    # init holds the machine's Claude Code against the same release
    from claude_automata import settings

    floor = ".".join(map(str, settings.CLAUDE_CODE_FLOOR))
    assert ranges == {f">={floor}"}
