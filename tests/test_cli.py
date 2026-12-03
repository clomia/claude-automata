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

    # a converged init leaves, for this repository on this machine, the versions
    # it converged at; where the catalog names none there is no fact to leave
    record = {str(tmp_path.resolve()): {"tx": "1.0.0"}}
    assert json.loads(convergence_record.read_text()) == record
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


def test_the_watch_reads_the_record_where_and_as_init_writes_it(tmp_path):
    """Two components, one fact: init's record of a convergence and
    version-up's reading of it — the same file, and the same key for one
    repository, which a linked worktree shares with its main working tree."""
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

    main, linked = tmp_path / "main", tmp_path / "linked"
    main.mkdir()
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run([*git, "init", "-q"], cwd=main, check=True)
    subprocess.run(
        [*git, "commit", "-q", "--allow-empty", "-m", "c"], cwd=main, check=True
    )
    subprocess.run(
        [*git, "worktree", "add", "-q", "--detach", str(linked)], cwd=main, check=True
    )
    for checkout in (main, linked):
        assert str(cli.home(checkout)) == watch.repository(str(checkout))[1]
    assert cli.home(linked) == main.resolve()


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


def test_update_converges_the_machine_and_touches_no_repository(
    tmp_path, monkeypatch, capsys, convergence_record
):
    """A session can sit in a repository that never adopted the plugins:
    `update` brings the machine's plugins and tools up and neither writes
    settings there nor records a convergence — and needs no repository at all."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cli.provision, "ensure_all", list)
    monkeypatch.setattr(cli.provision, "gh_auth_note", lambda: None)
    monkeypatch.setattr(cli.provision, "path_note", lambda outcomes: None)
    reached = []

    def machine_only(root, install):
        reached.append((root, install))
        return provision.Outcome("plugins", "ok", "all current")

    monkeypatch.setattr(cli.plugins, "ensure_plugins", machine_only)
    assert cli.update() == 0
    assert reached == [(None, False)]
    assert not (tmp_path / ".claude").exists() and not convergence_record.exists()
    assert capsys.readouterr().out.splitlines()[0].startswith("claude-automata ")


def test_update_records_a_repository_that_is_converged_as_it_stands(
    tmp_path, monkeypatch, capsys, convergence_record
):
    """A machine nobody attends never runs init, and its checkout must stay as
    it is.  The repository converged through its own pull request: where init
    would change nothing, update records it — reading, never writing.  Settings
    that adopted the plugins but differ are named as init's to converge; a
    repository that never adopted them gets neither a record nor a line."""
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cli.provision, "ensure_all", list)
    monkeypatch.setattr(cli.provision, "gh_auth_note", lambda: None)
    monkeypatch.setattr(cli.provision, "path_note", lambda outcomes: None)
    reached = []

    def plugin_step(root, install):
        reached.append((root.resolve(), install))
        return provision.Outcome("plugins", reached_status[0], "…")

    reached_status = ["ok"]
    monkeypatch.setattr(cli.plugins, "ensure_plugins", plugin_step)
    monkeypatch.setattr(cli.plugins, "published", lambda root: {"tx": "1.0.0"})
    path = tmp_path / ".claude" / "settings.json"

    assert cli.update() == 0  # never adopted
    assert reached == [(tmp_path.resolve(), False)]  # answers for it, installs nothing
    assert not convergence_record.exists() and not path.exists()
    assert "repository" not in capsys.readouterr().out

    path.parent.mkdir()
    behind = {"enabledPlugins": {"tx@claude-automata": True}}
    path.write_text(json.dumps(behind))
    assert cli.update() == 0
    assert not convergence_record.exists() and json.loads(path.read_text()) == behind
    assert "init converges it" in capsys.readouterr().out

    converged = json.dumps(settings.merged({"statusLine": {"type": "command"}}))
    path.write_text(converged)
    assert cli.update() == 0
    assert path.read_text() == converged
    record = {str(tmp_path.resolve()): {"tx": "1.0.0"}}
    assert json.loads(convergence_record.read_text()) == record
    assert "recorded" in capsys.readouterr().out

    # a machine that did not converge records nothing, whatever the settings say
    convergence_record.unlink()
    reached_status[0] = "failed"
    assert cli.update() == 1 and not convergence_record.exists()
    assert "recorded" not in capsys.readouterr().out
