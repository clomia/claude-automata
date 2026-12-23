import copy
import importlib.util
import json
import subprocess
from pathlib import Path

from claude_automata import cli, provision, settings


def test_init_outside_git_repo_writes_nothing(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert cli.init() == 1
    assert not (tmp_path / ".claude").exists()
    assert "not inside a git repository" in capsys.readouterr().err


def test_init_writes_settings_and_reports(
    tmp_path, monkeypatch, capsys, convergence_record
):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        cli.provision,
        "ensure_all",
        lambda: [provision.Outcome("gh", "ok", "/usr/bin/gh")],
    )
    monkeypatch.setattr(cli.provision, "gh_auth_note", lambda: None)
    monkeypatch.setattr(cli.provision, "path_note", lambda outcomes: None)
    monkeypatch.setattr(
        cli.plugins,
        "ensure_plugins",
        lambda root, install: provision.Outcome("plugins", "ok", "all installed"),
    )
    monkeypatch.setattr(cli.plugins, "published", lambda root: {"tx": "1.0.0"})

    assert cli.init() == 0
    data = json.loads((tmp_path / ".claude" / "settings.json").read_text())
    assert "permissions" not in data
    assert data["enabledPlugins"]["tx@claude-automata"] is True
    out = capsys.readouterr().out
    assert out.splitlines()[0].startswith("claude-automata ")
    assert "settings" in out and "gh" in out and "plugins" in out

    # rerun converges: nothing else to write, same content
    before = (tmp_path / ".claude" / "settings.json").read_text()
    assert cli.init() == 0
    assert (tmp_path / ".claude" / "settings.json").read_text() == before

    # a converged init leaves the machine's record: the versions it converged at
    # and what it writes, as data; where the catalog names no version there is
    # no fact to leave
    record = json.loads(convergence_record.read_text())
    assert record["versions"] == {"tx": "1.0.0"}
    assert [["model"], "opus[1m]"] in record["requires"]
    assert record["refuses"] == [
        [["permissions", "defaultMode"], ["bypassPermissions", "auto"]]
    ]
    assert [group for _, _, group in record["hooks"]] == data["hooks"]["SessionStart"]
    convergence_record.unlink()
    monkeypatch.setattr(cli.plugins, "published", lambda root: {})
    assert cli.init() == 0 and not convergence_record.exists()


def test_init_fails_when_provisioning_fails(
    tmp_path, monkeypatch, capsys, convergence_record
):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        cli.provision,
        "ensure_all",
        lambda: [provision.Outcome("node", "failed", "boom")],
    )
    monkeypatch.setattr(cli.provision, "gh_auth_note", lambda: None)
    monkeypatch.setattr(cli.provision, "path_note", lambda outcomes: None)
    monkeypatch.setattr(
        cli.plugins,
        "ensure_plugins",
        lambda root, install: provision.Outcome("plugins", "deferred", plugins_note),
    )
    assert cli.init() == 1
    assert not convergence_record.exists()


plugins_note = "claude CLI not on PATH"


def test_plugin_convergence_runs_after_settings_write(tmp_path, monkeypatch):
    """The claude CLI re-writes settings during install; init's write must come
    first so the final file is the union of both."""
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cli.provision, "ensure_all", list)
    monkeypatch.setattr(cli.provision, "gh_auth_note", lambda: None)
    monkeypatch.setattr(cli.provision, "path_note", lambda outcomes: None)
    settings_path = tmp_path / ".claude" / "settings.json"

    def install(root, install):
        data = json.loads(settings_path.read_text())
        assert data["enabledPlugins"]["tx@claude-automata"] is True
        data["enabledPlugins"]["extra@claude-automata"] = True
        settings_path.write_text(json.dumps(data))
        return provision.Outcome("plugins", "installed", "tx")

    monkeypatch.setattr(cli.plugins, "ensure_plugins", install)
    assert cli.init() == 0
    final = json.loads(settings_path.read_text())
    assert final["enabledPlugins"]["extra@claude-automata"] is True
    assert final["model"] == "opus[1m]"


def test_init_succeeds_when_plugins_deferred(
    tmp_path, monkeypatch, capsys, convergence_record
):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cli.provision, "ensure_all", list)
    monkeypatch.setattr(cli.provision, "gh_auth_note", lambda: None)
    monkeypatch.setattr(cli.provision, "path_note", lambda outcomes: None)
    monkeypatch.setattr(
        cli.plugins,
        "ensure_plugins",
        lambda root, install: provision.Outcome("plugins", "deferred", plugins_note),
    )
    assert cli.init() == 0
    assert "deferred" in capsys.readouterr().out
    assert not convergence_record.exists()  # nothing was installed to converge on


def test_the_watch_judges_settings_exactly_as_init_would_write_them(
    convergence_record,
):
    """Two components, one judgment.  The CLI records what it writes as data,
    and version-up holds a checkout's settings against that record: for any
    settings, the watch finds them satisfied exactly when init would leave
    them as they are — and it reads the record from the file the CLI writes."""
    record = Path.home() / ".local" / "share" / "claude-automata" / "converged.json"
    assert provision.SHARE / "converged.json" == record
    source = Path(__file__).parents[1] / "plugins/version-up/src/updater.py"
    assert (
        'CONVERGED = Path.home() / ".local" / "share" / "claude-automata" / "converged.json"'
        in source.read_text()
    )
    spec = importlib.util.spec_from_file_location("version_up_updater", source)
    watch = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(watch)

    assert cli.record_convergence({"tx": "1.0.0"})
    written = json.loads(convergence_record.read_text())
    converged = settings.merged({"statusLine": {"type": "command"}})

    def changed(**edits):
        return {**copy.deepcopy(converged), **edits}

    entry = converged["extraKnownMarketplaces"]["claude-automata"]
    [group] = converged["hooks"]["SessionStart"]
    mine = {"type": "command", "command": "./mine.sh"}
    earlier = {**group["hooks"][0], "timeout": 5}

    def starting(*groups):
        return changed(hooks={"SessionStart": list(groups)})

    samples = [
        {},
        converged,
        changed(model="claude-opus-5-5[1m]"),
        changed(autoCompactWindow=400000),
        changed(env={}),
        changed(env={"CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH": "5", "HTTP_PROXY": "x"}),
        changed(
            enabledPlugins={**converged["enabledPlugins"], "tx@claude-automata": False}
        ),
        changed(
            enabledPlugins={**converged["enabledPlugins"], "other@elsewhere": True}
        ),
        changed(
            extraKnownMarketplaces={"claude-automata": {**entry, "autoUpdate": True}}
        ),
        changed(
            extraKnownMarketplaces={"claude-automata": {"source": {"source": "git"}}}
        ),
        changed(permissions={"defaultMode": "bypassPermissions"}),
        changed(permissions={"defaultMode": "plan", "allow": ["Bash(ls)"]}),
        changed(alwaysThinkingEnabled=False, idleCompaction=True),
        changed(hooks={}),
        changed(hooks={**converged["hooks"], "Stop": [{"hooks": [mine]}]}),
        starting({"hooks": [mine, {"type": "mcp_tool", "tool": "t"}]}, group),
        starting({**group, "hooks": [mine, *group["hooks"]]}),
        starting({**group, "matcher": "startup"}),
        starting({**group, "hooks": [earlier]}),
        starting({**group, "hooks": [earlier]}, group),
        starting(group, group),
    ]
    data = [written[key] for key in ("requires", "refuses", "hooks")]
    for sample in samples:
        satisfied = watch.satisfies(sample, *data)
        assert satisfied == (settings.merged(sample) == sample), sample
    assert not watch.satisfies(converged, "not a list", *data[1:])


def test_an_old_claude_code_holds_the_plugins_as_they_are(
    tmp_path, monkeypatch, capsys, convergence_record
):
    """Refreshing the marketplace under a Claude Code the plugins do not run
    on can leave them unable to load, with no update to take.  init says what
    to update first and touches neither the catalog nor the installs."""
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cli.provision, "ensure_all", list)
    monkeypatch.setattr(cli.provision, "gh_auth_note", lambda: None)
    monkeypatch.setattr(cli.provision, "path_note", lambda outcomes: None)
    monkeypatch.setattr(
        cli.plugins,
        "ensure_claude",
        lambda: provision.Outcome("claude", "failed", "2.1.317 is older"),
    )

    def touched(root, install):
        raise AssertionError("the plugins must be left as they are")

    monkeypatch.setattr(cli.plugins, "ensure_plugins", touched)
    assert cli.init() == 1
    assert "left as they are" in capsys.readouterr().out
    assert not convergence_record.exists()


def test_update_converges_the_machine_and_writes_no_repository(
    tmp_path, monkeypatch, capsys, convergence_record
):
    """`update` brings the machine's plugins and tools up and records what the
    machine converged to — needing no repository at all, and saying nothing
    of one where there is none."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cli.provision, "ensure_all", list)
    monkeypatch.setattr(cli.provision, "gh_auth_note", lambda: None)
    monkeypatch.setattr(cli.provision, "path_note", lambda outcomes: None)
    reached = []

    def machine_only(root, install):
        reached.append((root, install))
        return provision.Outcome("plugins", "ok", "all current")

    monkeypatch.setattr(cli.plugins, "ensure_plugins", machine_only)
    monkeypatch.setattr(cli.plugins, "published", lambda root: {"tx": "1.0.0"})
    assert cli.update() == 0
    assert reached == [(None, False)]
    assert not (tmp_path / ".claude").exists()
    assert json.loads(convergence_record.read_text())["versions"] == {"tx": "1.0.0"}
    out = capsys.readouterr().out
    assert (
        out.splitlines()[0].startswith("claude-automata ") and "repository" not in out
    )


def test_update_says_where_the_repository_stands_and_never_writes_it(
    tmp_path, monkeypatch, capsys, convergence_record
):
    """A machine nobody attends never runs init, and its checkout must stay as
    it is.  update records the machine and reads the checkout: where init
    would change nothing it says so; settings that adopted the plugins but
    differ are named as init's to converge; a repository that never adopted
    them gets no line.  The record is the machine's either way — and none is
    written when the machine did not converge."""
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cli.provision, "ensure_all", list)
    monkeypatch.setattr(cli.provision, "gh_auth_note", lambda: None)
    monkeypatch.setattr(cli.provision, "path_note", lambda outcomes: None)
    reached = []
    status = ["ok"]

    def plugin_step(root, install):
        reached.append((root.resolve(), install))
        return provision.Outcome("plugins", status[0], "…")

    monkeypatch.setattr(cli.plugins, "ensure_plugins", plugin_step)
    monkeypatch.setattr(cli.plugins, "published", lambda root: {"tx": "1.0.0"})
    path = tmp_path / ".claude" / "settings.json"

    assert cli.update() == 0  # never adopted
    assert reached == [(tmp_path.resolve(), False)]  # answers for it, installs nothing
    assert convergence_record.exists() and not path.exists()
    assert "repository" not in capsys.readouterr().out

    path.parent.mkdir()
    behind = {"enabledPlugins": {"tx@claude-automata": True}}
    path.write_text(json.dumps(behind))
    assert cli.update() == 0
    assert json.loads(path.read_text()) == behind
    assert "init converges it" in capsys.readouterr().out

    converged = json.dumps(settings.merged({"statusLine": {"type": "command"}}))
    path.write_text(converged)
    assert cli.update() == 0
    assert path.read_text() == converged
    out = capsys.readouterr().out
    assert "repository ok converged as it stands — recorded" in out

    convergence_record.unlink()
    status[0] = "failed"
    assert cli.update() == 1 and not convergence_record.exists()
    assert "repository" not in capsys.readouterr().out
