import json
import subprocess
from pathlib import Path

from claude_automata import cli, provision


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
        lambda root: provision.Outcome("plugins", "ok", "all installed"),
    )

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

    # a converged init leaves its record for this repository, on this machine
    assert list(json.loads(convergence_record.read_text())) == [str(tmp_path.resolve())]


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
        lambda root: provision.Outcome("plugins", "deferred", plugins_note),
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

    def install(root):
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
        lambda root: provision.Outcome("plugins", "deferred", plugins_note),
    )
    assert cli.init() == 0
    assert "deferred" in capsys.readouterr().out
    assert not convergence_record.exists()  # nothing was installed to converge on


def test_the_alert_reads_the_record_where_init_writes_it():
    """Two components, one file: init's record of a convergence and
    version-up's reading of it."""
    record = Path.home() / ".local" / "share" / "claude-automata" / "converged.json"
    assert provision.SHARE / "converged.json" == record
    alert = Path(__file__).parents[1] / "plugins/version-up/src/updater.py"
    assert (
        'CONVERGED = Path.home() / ".local" / "share" / "claude-automata" / "converged.json"'
        in alert.read_text()
    )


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

    def touched(root):
        raise AssertionError("the plugins must be left as they are")

    monkeypatch.setattr(cli.plugins, "ensure_plugins", touched)
    assert cli.init() == 1
    assert "left as they are" in capsys.readouterr().out
    assert not convergence_record.exists()
