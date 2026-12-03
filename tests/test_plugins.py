import json

from claude_automata import plugins
from claude_automata.settings import MARKETPLACE, plugin_names

PUBLISHED = "1.0.0"
# Taken before the suite's fixture stands in for it (conftest).
ensure_claude = plugins.ensure_claude


def catalog(root):
    """A marketplace clone as the CLI keeps it: the manifest and each plugin's
    own, all at PUBLISHED."""
    home = root / "catalog"
    entries = [{"name": name, "source": f"./plugins/{name}"} for name in plugin_names()]
    (home / ".claude-plugin").mkdir(parents=True, exist_ok=True)
    (home / ".claude-plugin" / "marketplace.json").write_text(
        json.dumps({"plugins": entries})
    )
    for name in plugin_names():
        manifest = home / "plugins" / name / ".claude-plugin"
        manifest.mkdir(parents=True, exist_ok=True)
        (manifest / "plugin.json").write_text(json.dumps({"version": PUBLISHED}))
    return home


def fake_run_claude(
    calls, root, listed=None, fail_install=(), others=(), readable=True, skipped=()
):
    """run_claude stand-in — `listed` names appear installed at project scope
    and current (None = the list probe itself fails); installs in
    `fail_install` error; `others` are further rows of the list, as the CLI
    gives them; `readable` False hides the catalog; an update run from a
    directory in `skipped` exits 0 without updating, as the CLI does when
    another session holds the version folder."""

    def run(args, cwd):
        calls.append((args, cwd))
        if args[:3] == ["plugin", "marketplace", "list"]:
            if not readable:
                return None, "no listing"
            entry = {"name": MARKETPLACE, "installLocation": str(catalog(root))}
            return json.dumps([entry]), ""
        if args[:2] == ["plugin", "list"]:
            if listed is None:
                return None, "probe down"
            entries = [
                {
                    "id": f"{name}@{MARKETPLACE}",
                    "scope": "project",
                    "projectPath": str(root),
                    "version": PUBLISHED,
                }
                for name in listed
            ]
            return json.dumps([*entries, *others]), ""
        if args[:2] == ["plugin", "install"]:
            name = args[2].split("@")[0]
            return (None, "HTTP 500") if name in fail_install else ("ok", "")
        if args[:2] == ["plugin", "update"]:
            if cwd in skipped:
                held = {"updateOutcome": "skipped", "message": "folder in use"}
                return json.dumps(held), ""
            result = {"updateOutcome": "updated", "newVersion": PUBLISHED}
            return json.dumps(result), ""
        return "ok", ""

    return run


def converge(monkeypatch, tmp_path, **fake_kwargs):
    calls = []
    monkeypatch.setattr(plugins.shutil, "which", lambda name: "/usr/bin/claude")
    monkeypatch.setattr(
        plugins, "run_claude", fake_run_claude(calls, tmp_path, **fake_kwargs)
    )
    return plugins.ensure_plugins(tmp_path), calls


def installs(calls):
    return [
        args[2].split("@")[0] for args, _ in calls if args[:2] == ["plugin", "install"]
    ]


def test_fresh_repo_installs_everything(monkeypatch, tmp_path):
    outcome, calls = converge(monkeypatch, tmp_path, listed=[])
    assert outcome.status == "installed"
    assert installs(calls) == plugin_names()
    assert all(name in outcome.note for name in plugin_names())
    marketplace = [args for args, _ in calls if args[:2] == ["plugin", "marketplace"]]
    assert [args[2] for args in marketplace][:2] == ["add", "update"]


def test_rerun_with_all_installed_is_satisfied(monkeypatch, tmp_path):
    outcome, calls = converge(monkeypatch, tmp_path, listed=plugin_names())
    assert outcome.status == "ok"
    assert installs(calls) == []


def test_list_probe_failure_falls_through_to_full_install(monkeypatch, tmp_path):
    outcome, calls = converge(monkeypatch, tmp_path, listed=None)
    assert outcome.status == "installed"
    assert installs(calls) == plugin_names()


def test_list_shape_drift_falls_through_to_full_install(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(plugins.shutil, "which", lambda name: "/usr/bin/claude")
    drifted = fake_run_claude(calls, tmp_path, listed=[])

    def run(args, cwd):
        if args[:2] == ["plugin", "list"]:
            calls.append((args, cwd))
            return '{"plugins": [null]}', ""
        return drifted(args, cwd)

    monkeypatch.setattr(plugins, "run_claude", run)
    outcome = plugins.ensure_plugins(tmp_path)
    assert outcome.status == "installed"
    assert installs(calls) == plugin_names()


def test_partial_failure_continues_and_reports(monkeypatch, tmp_path):
    failing = plugin_names()[0]
    outcome, calls = converge(monkeypatch, tmp_path, listed=[], fail_install={failing})
    assert outcome.status == "failed"
    assert failing in outcome.note and "HTTP 500" in outcome.note
    assert installs(calls) == plugin_names()


def test_missing_claude_cli_defers(monkeypatch, tmp_path):
    monkeypatch.setattr(plugins.shutil, "which", lambda name: None)
    monkeypatch.setattr(plugins, "CLAUDE_STANDARD_PATHS", ())
    outcome = plugins.ensure_plugins(tmp_path)
    assert outcome.status == "deferred"
    assert "re-run init" in outcome.note


def test_claude_off_path_resolves_from_standard_location(monkeypatch, tmp_path):
    fake_claude = tmp_path / "claude"
    fake_claude.write_text("")
    monkeypatch.setattr(plugins.shutil, "which", lambda name: None)
    monkeypatch.setattr(
        plugins, "CLAUDE_STANDARD_PATHS", (tmp_path / "absent", fake_claude)
    )
    calls = []
    monkeypatch.setattr(
        plugins, "run_claude", fake_run_claude(calls, tmp_path, listed=[])
    )
    outcome = plugins.ensure_plugins(tmp_path)
    assert outcome.status == "installed"
    assert installs(calls) == plugin_names()


def test_marketplace_failure_reports_reason(monkeypatch, tmp_path):
    monkeypatch.setattr(plugins.shutil, "which", lambda name: "/usr/bin/claude")
    monkeypatch.setattr(plugins, "run_claude", lambda args, cwd: (None, "no network"))
    outcome = plugins.ensure_plugins(tmp_path)
    assert outcome.status == "failed"
    assert "no network" in outcome.note


def test_what_the_marketplace_no_longer_publishes_is_retired(monkeypatch, tmp_path):
    """A renamed plugin stays installed under its old name and fails to load.
    init uninstalls it where this run reaches — machine-wide and in this
    repository — and leaves alone another repository's, and a plugin it does
    not know: an older init must not take a newer plugin for a retired one."""
    monkeypatch.setattr(plugins, "RETIRED", ("gone",))
    gone = f"gone@{MARKETPLACE}"
    others = [
        {"id": gone, "scope": "user"},
        {"id": gone, "scope": "project", "projectPath": str(tmp_path)},
        {"id": gone, "scope": "project", "projectPath": "/another/repository"},
        {"id": f"newer-than-this-init@{MARKETPLACE}", "scope": "user"},
    ]
    outcome, calls = converge(
        monkeypatch, tmp_path, listed=plugin_names(), others=others
    )
    uninstalls = [args[2:] for args, _ in calls if args[:2] == ["plugin", "uninstall"]]
    assert uninstalls == [[gone, "--scope", "user"], [gone, "--scope", "project"]]
    assert outcome.status == "installed" and outcome.note == "retired: gone, gone"


def test_installs_behind_or_broken_are_updated_wherever_they_are(monkeypatch, tmp_path):
    """The catalog init refreshes is the machine's: an install left behind
    can stop loading, in whatever repository it sits.  Each is updated at its
    own scope, from its own repository — a current one, a managed one and one
    whose repository is gone are left alone."""
    other = tmp_path / "another-repository"
    other.mkdir()
    name = plugin_names()[0]
    row = {"id": f"{name}@{MARKETPLACE}", "version": "0.9.0"}
    others = [
        {**row, "scope": "user"},
        {**row, "scope": "project", "projectPath": str(other)},
        {**row, "scope": "project", "projectPath": str(tmp_path / "gone")},
        {**row, "scope": "managed"},
        {**row, "scope": "local", "projectPath": str(other), "version": PUBLISHED},
        {
            **row,
            "scope": "local",
            "projectPath": str(tmp_path),
            "version": PUBLISHED,
            "errors": ["Dependency is not installed"],
        },
    ]
    outcome, calls = converge(
        monkeypatch, tmp_path, listed=plugin_names(), others=others
    )
    updates = [
        (args[4], cwd) for args, cwd in calls if args[:2] == ["plugin", "update"]
    ]
    assert updates == [("user", tmp_path), ("project", other), ("local", tmp_path)]
    assert outcome.status == "installed" and "0.9.0 -> 1.0.0" in outcome.note


def test_an_unreadable_catalog_takes_nothing_for_current(monkeypatch, tmp_path):
    _, calls = converge(monkeypatch, tmp_path, listed=plugin_names(), readable=False)
    updated = [args[2] for args, _ in calls if args[:2] == ["plugin", "update"]]
    assert updated == [f"{name}@{MARKETPLACE}" for name in plugin_names()]


def test_claude_code_is_held_against_the_release_the_plugins_run_on(monkeypatch):
    monkeypatch.setattr(plugins, "CLAUDE_CODE_FLOOR", (2, 1, 334))
    reports = {"old": "2.1.317 (Claude Code)", "new": "2.1.335 (Claude Code)"}

    def run(report):
        monkeypatch.setattr(plugins, "run_claude", lambda args, cwd: (report, ""))
        return ensure_claude()

    assert run(reports["new"]).status == "ok"
    old = run(reports["old"])
    assert old.status == "failed" and "claude update" in old.note
    assert run("a build without a number").status == "ok"


def test_an_update_the_cli_skipped_is_not_an_update(monkeypatch, tmp_path):
    """The CLI exits 0 when it skips an update — another session holds the
    version folder.  That install is still behind: here or machine-wide it
    fails this convergence; in another repository it is named as that
    repository's to finish, and this one converges."""
    other = tmp_path / "another-repository"
    other.mkdir()
    row = {"id": f"{plugin_names()[0]}@{MARKETPLACE}", "version": "0.9.0"}
    elsewhere = [{**row, "scope": "project", "projectPath": str(other)}]
    outcome, _ = converge(
        monkeypatch, tmp_path, listed=plugin_names(), others=elsewhere, skipped={other}
    )
    assert outcome.status == "installed"
    assert "still behind in other repositories" in outcome.note
    assert "folder in use" in outcome.note and "->" not in outcome.note

    machine_wide = [{**row, "scope": "user"}]
    outcome, _ = converge(
        monkeypatch,
        tmp_path,
        listed=plugin_names(),
        others=machine_wide,
        skipped={tmp_path},
    )
    assert outcome.status == "failed" and "folder in use" in outcome.note


def test_with_no_repository_only_the_machine_is_converged(monkeypatch, tmp_path):
    """`update` has no repository: installs are brought up wherever they sit
    and the machine-wide retired one goes, but nothing is installed into the
    directory it runs from and nothing pinned to a repository is uninstalled."""
    monkeypatch.setattr(plugins, "RETIRED", ("gone",))
    monkeypatch.chdir(tmp_path)
    name = plugin_names()[0]
    others = [
        {"id": f"{name}@{MARKETPLACE}", "scope": "user", "version": "0.9.0"},
        {"id": f"gone@{MARKETPLACE}", "scope": "user"},
        {"id": f"gone@{MARKETPLACE}", "scope": "project", "projectPath": str(tmp_path)},
    ]
    calls = []
    monkeypatch.setattr(plugins.shutil, "which", lambda name: "/usr/bin/claude")
    monkeypatch.setattr(
        plugins,
        "run_claude",
        fake_run_claude(calls, tmp_path, listed=[], others=others),
    )
    outcome = plugins.ensure_plugins(None)
    assert installs(calls) == []
    uninstalls = [args[2:] for args, _ in calls if args[:2] == ["plugin", "uninstall"]]
    assert uninstalls == [[f"gone@{MARKETPLACE}", "--scope", "user"]]
    assert outcome.note == f"updated: user ({name} 0.9.0 -> 1.0.0) | retired: gone"
