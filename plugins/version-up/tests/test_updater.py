"""Tests for the marketplace-wide updater — version math, both version readers,
and the end-to-end emit/cooldown/clear behavior of the hook entry point."""

import io
import json
import subprocess
import time
from types import SimpleNamespace

from src import updater


def test_is_newer_strict_and_robust():
    assert updater.is_newer("0.6.0", "0.5.0") is True
    assert updater.is_newer("0.5.0", "0.5.0") is False
    assert updater.is_newer("0.5.0", "0.6.0") is False
    assert updater.is_newer("0.6.0", "unknown") is False


def test_outdated_reports_only_installed_and_behind():
    remote = {"a": "2.0.0", "b": "1.0.0", "c": "9.9.9"}
    local = {"b": "1.0.0", "a": "1.0.0", "d": "1.0.0"}
    assert updater.outdated(remote, local) == ["a 1.0.0 > 2.0.0"]


def test_the_persons_line_names_one_command_whatever_is_behind():
    behind = updater.build_message(["ploop 0.1.0 > 0.2.0", "tx 1.0.0 > 1.1.0"])
    assert "[ploop 0.1.0 > 0.2.0] [tx 1.0.0 > 1.1.0]" in behind
    for line in (behind, updater.build_message([])):
        assert line.startswith("Claude-automata")
        assert line.endswith(f"/{updater.UPDATE_COMMAND}")


def test_fetch_remote_versions_joins_sources_and_skips_bad_manifests(monkeypatch):
    documents = {
        f"{updater.RAW_ROOT}/.claude-plugin/marketplace.json": {
            "plugins": [
                {"name": "ploop", "source": "./plugins/ploop"},
                {"name": "broken", "source": "./plugins/broken"},
                "not-an-entry",
            ]
        },
        f"{updater.RAW_ROOT}/plugins/ploop/.claude-plugin/plugin.json": {
            "version": "1.0.0"
        },
        f"{updater.RAW_ROOT}/plugins/broken/.claude-plugin/plugin.json": None,
    }
    monkeypatch.setattr(updater, "http_json", documents.get)
    assert updater.fetch_remote_versions() == {"ploop": "1.0.0"}


def test_fetch_remote_versions_none_when_listing_unreachable(monkeypatch):
    monkeypatch.setattr(updater, "http_json", lambda url: None)
    assert updater.fetch_remote_versions() is None


def listing(monkeypatch, rows: list[dict], returncode: int = 0) -> None:
    """`claude plugin list --json` answers this; git is git."""
    real = subprocess.run

    def run(command, **options):
        if command[0] != "claude":
            return real(command, **options)
        return SimpleNamespace(returncode=returncode, stdout=json.dumps(rows))

    monkeypatch.setattr(updater.subprocess, "run", run)


GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]


def repository(at) -> None:
    at.mkdir(parents=True)
    subprocess.run([*GIT, "init", "-q"], cwd=at, check=True)
    subprocess.run(
        [*GIT, "commit", "-q", "--allow-empty", "-m", "c"], cwd=at, check=True
    )


def test_what_runs_is_the_first_listed_install_that_reaches_the_session(
    tmp_path, monkeypatch
):
    main, linked, nested = tmp_path / "main", tmp_path / "linked", tmp_path / "main/own"
    repository(main)
    subprocess.run(
        [*GIT, "worktree", "add", "-q", "--detach", str(linked)], cwd=main, check=True
    )
    repository(nested)
    (main / "sub").mkdir()
    plain = tmp_path / "plain"
    (plain / "sub").mkdir(parents=True)

    def row(version: str, project=None, **changes) -> dict:
        scope = {"scope": "project", "projectPath": str(project)} if project else {}
        base = {"id": "ploop@claude-automata", "enabled": True, "scope": "user"}
        return {**base, "version": version, **scope, **changes}

    def runs(session, *rows: dict) -> dict[str, str]:
        listing(monkeypatch, list(rows))
        return updater.versions_of(updater.session_plugins(str(session)))

    stale, current = "0.4.0", {"ploop": "0.5.0"}
    # the row a session in a subfolder leaves behind, and no update moves
    assert runs(main / "sub", row("0.5.0", main), row(stale, main / "sub")) == current
    # an old install that does run is behind, whatever is listed after it
    for made_in in (main, main / "sub", main / "gone", linked):
        for session in (main, main / "sub", linked):
            assert runs(session, row(stale, made_in), row("0.5.0")) == {"ploop": stale}
    # what is another repository's, or another folder's outside one, does not reach
    for made_in, session in ((main, nested), (nested, main), (plain, plain / "sub")):
        assert runs(session, row(stale, made_in), row("0.5.0")) == current
    # nor does what is off, or another marketplace's
    off, other = row(stale, enabled=False), row(stale, id="ploop@another-market")
    assert runs(main, off, other, row("0.5.0", scope="managed")) == current


def test_session_project_prefers_env_over_payload_cwd(monkeypatch):
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    assert updater.session_project({"cwd": "/p"}) == "/p"
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", "/env")
    assert updater.session_project({"cwd": "/p"}) == "/env"
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    assert updater.session_project({}) is None


def test_no_plugins_when_the_cli_fails(monkeypatch):
    listing(monkeypatch, [], returncode=1)
    assert updater.session_plugins("/work/here") == []
    monkeypatch.setattr(
        updater.subprocess,
        "run",
        lambda *a, **k: (_ for _ in ()).throw(OSError("no claude")),
    )
    assert updater.session_plugins("/work/here") == []


class TestCheckForUpdate:
    def arrange(self, tmp_path, monkeypatch, installed: dict[str, str]):
        data = tmp_path / "data"
        monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(data))
        monkeypatch.setattr("sys.stdin", io.StringIO(""))
        monkeypatch.setattr(
            updater,
            "session_plugins",
            lambda project_dir=None: [
                {"id": f"{name}@claude-automata", "version": version}
                for name, version in installed.items()
            ],
        )
        return data / updater.CACHE_FILENAME

    def test_emits_fresh_then_reuses_cache_within_cooldown(
        self, tmp_path, monkeypatch, capsys
    ):
        self.arrange(tmp_path, monkeypatch, {"ploop": "0.1.0"})
        monkeypatch.setattr(
            updater, "fetch_remote_versions", lambda: {"ploop": "9.9.9"}
        )
        updater.check_for_update()
        assert "[ploop 0.1.0 > 9.9.9]" in capsys.readouterr().out

        def unexpected_fetch():
            raise AssertionError("fetch must be cooled")

        monkeypatch.setattr(updater, "fetch_remote_versions", unexpected_fetch)
        updater.check_for_update()
        assert "[ploop 0.1.0 > 9.9.9]" in capsys.readouterr().out

    def test_clears_the_moment_local_is_current(self, tmp_path, monkeypatch, capsys):
        cache_file = self.arrange(tmp_path, monkeypatch, {"ploop": "9.9.9"})
        cache_file.parent.mkdir(parents=True)
        updater.save_cache(
            cache_file,
            {"last_check_ts": time.time(), "remote_versions": {"ploop": "9.9.9"}},
        )
        updater.check_for_update()
        assert capsys.readouterr().out == ""

    def test_offline_claims_window_and_stays_silent(
        self, tmp_path, monkeypatch, capsys
    ):
        cache_file = self.arrange(tmp_path, monkeypatch, {"ploop": "0.1.0"})
        monkeypatch.setattr(updater, "fetch_remote_versions", lambda: None)
        updater.check_for_update()
        assert capsys.readouterr().out == ""
        assert json.loads(cache_file.read_text())["last_check_ts"] > 0


REQUIRES = [[["model"], "opus[1m]"], [["env", "DEPTH"], "5"]]
REFUSES = [[["permissions", "defaultMode"], ["bypassPermissions", "auto"]]]
GROUP = {"matcher": "startup", "hooks": [{"type": "command", "command": "fill in"}]}
HOOKS = [["SessionStart", "fill in", GROUP]]
CONVERGED_SETTINGS = {
    "model": "opus[1m]",
    "env": {"DEPTH": "5", "OTHER": "x"},
    "hooks": {"SessionStart": [{"hooks": [{"command": "the host's"}]}, GROUP]},
}


def record_of(versions: dict, **changes) -> str:
    written = {"requires": REQUIRES, "refuses": REFUSES, "hooks": HOOKS}
    return json.dumps({"versions": versions, **written, **changes})


def test_a_session_is_held_against_what_its_machine_converged_to(tmp_path, monkeypatch):
    """The CLI records what a machine converged to: the plugin versions, and
    what init writes, as data.  A session running a newer plugin — or one the
    record does not hold — has yet to follow, and so has a checkout whose
    settings are not what the record names.  The record carries no path: any
    checkout with those settings is converged, with nothing run in it."""
    record = tmp_path / "converged.json"
    monkeypatch.setattr(updater, "CONVERGED", record)
    versions = {"tx": "1.2.0", "ploop": "0.9.0"}

    assert updater.unconverged(
        versions, CONVERGED_SETTINGS
    )  # the machine never converged
    record.write_text(record_of({"tx": "1.1.0", "ploop": "0.9.0"}))
    assert updater.unconverged(versions, CONVERGED_SETTINGS)  # tx moved since
    record.write_text(record_of(versions))
    assert not updater.unconverged(versions, CONVERGED_SETTINGS)
    assert not updater.unconverged(
        {"tx": "1.1.0"}, CONVERGED_SETTINGS
    )  # older: outdated's
    assert updater.unconverged({**versions, "refine": "0.1.0"}, CONVERGED_SETTINGS)

    for settings in (
        {},
        {**CONVERGED_SETTINGS, "model": "pinned-id"},
        {**CONVERGED_SETTINGS, "env": {}},
        {**CONVERGED_SETTINGS, "env": "not a mapping"},
        {**CONVERGED_SETTINGS, "permissions": {"defaultMode": "auto"}},
        {**CONVERGED_SETTINGS, "hooks": {}},
        {**CONVERGED_SETTINGS, "hooks": {"SessionStart": "not a list"}},
    ):
        assert updater.unconverged(versions, settings), settings
    assert not updater.unconverged(
        versions, {**CONVERGED_SETTINGS, "permissions": {"defaultMode": "plan"}}
    )
    start = [*CONVERGED_SETTINGS["hooks"]["SessionStart"], {"matcher": "startup"}]
    hosts = {**CONVERGED_SETTINGS["hooks"], "SessionStart": start}
    assert not updater.unconverged(versions, {**CONVERGED_SETTINGS, "hooks": hosts})

    # a record in an earlier form — a time, versions under a path, or one
    # without the hooks — is none
    for earlier in (
        json.dumps({"/work/here": "2026-12-03T05:00:00+00:00"}),
        json.dumps({"/work/here": versions}),
        record_of(versions, hooks=None),
    ):
        record.write_text(earlier)
        assert updater.unconverged(versions, CONVERGED_SETTINGS)
    assert not updater.unconverged(
        {}, CONVERGED_SETTINGS
    )  # no plugin, nothing to follow


def test_the_repository_is_where_the_session_sits(tmp_path):
    """Its root holds its settings — a linked worktree's own root, with its
    own copy of them.  Outside a repository there is none."""
    main, linked = tmp_path / "main", tmp_path / "linked"
    repository(main)
    subprocess.run(
        [*GIT, "worktree", "add", "-q", "--detach", str(linked)], cwd=main, check=True
    )
    (main / "sub").mkdir()
    assert updater.repository(str(main / "sub")) == str(main.resolve())
    assert updater.repository(str(linked)) == str(linked.resolve())
    assert updater.repository(str(tmp_path)) is None
    assert updater.repository(None) is None


def test_a_start_says_what_is_behind_to_the_person_and_to_the_agent(
    tmp_path, monkeypatch, capsys
):
    """Behind the published versions, or not yet followed by its machine or
    its repository, the installation is brought up to date by one piece of
    work: the person's line names its command, the agent is told in words —
    to say it once, do it on the user's word, and leave it in an unattended
    run.  An installation that is current starts in silence."""
    monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(tmp_path / "data"))
    monkeypatch.setattr(updater, "CONVERGED", tmp_path / "converged.json")
    root = tmp_path / "work"
    (root / ".claude").mkdir(parents=True)
    (root / ".claude" / "settings.json").write_text(json.dumps(CONVERGED_SETTINGS))
    monkeypatch.setattr(updater, "repository", lambda project_dir: str(root))
    monkeypatch.setattr(updater, "adopted", lambda found: found == str(root))
    row = {"id": f"tx@{updater.MARKETPLACE}", "scope": "user", "version": "1.0.0"}
    monkeypatch.setattr(updater, "session_plugins", lambda project: [row])

    def start(published: str) -> dict:
        monkeypatch.setattr(updater, "fetch_remote_versions", lambda: {"tx": published})
        monkeypatch.setattr(updater.sys, "stdin", io.StringIO("{}"))
        (tmp_path / "data" / updater.CACHE_FILENAME).unlink(missing_ok=True)
        updater.check_for_update()
        out = capsys.readouterr().out
        return json.loads(out) if out else {}

    for published, said in (
        ("1.1.0", "[tx 1.0.0 > 1.1.0]"),
        ("1.0.0", "yet to follow"),
    ):
        told = start(published)
        context = told["hookSpecificOutput"]["additionalContext"]
        assert said in told["systemMessage"] and said in context
        assert told["systemMessage"].endswith(f"/{updater.UPDATE_COMMAND}")
        assert told["hookSpecificOutput"]["hookEventName"] == "SessionStart"
        for part in ("once the user agrees", "unattended", "init", updater.INSTALL_DOC):
            assert part in context
    (tmp_path / "converged.json").write_text(record_of({"tx": "1.0.0"}))
    assert start("1.0.0") == {}
    # ... until the checkout's own settings stop holding what the record names
    (root / ".claude" / "settings.json").write_text(json.dumps({"model": "other"}))
    assert "yet to follow" in start("1.0.0")["systemMessage"]

    # A repository that never adopted the plugins has nothing to converge:
    # current, it hears nothing; behind, only the machine is brought up.
    monkeypatch.setattr(updater, "adopted", lambda found: False)
    assert start("1.0.0") == {}
    context = start("1.1.0")["hookSpecificOutput"]["additionalContext"]
    assert "claude-automata@latest update" in context
    assert "stays as it is" in context and updater.INSTALL_DOC not in context
    # ... and so has a session outside any repository
    monkeypatch.setattr(updater, "repository", lambda project_dir: None)
    assert "claude-automata@latest update" in str(start("1.1.0"))


def test_a_repository_adopted_the_plugins_when_its_own_settings_enable_one(tmp_path):
    """What `init` writes, and what an install at project or local scope
    writes.  The user's own scope enabling them says nothing of a repository."""
    root = str(tmp_path)
    assert not updater.adopted(root)
    (tmp_path / ".claude").mkdir()
    settings = tmp_path / ".claude" / "settings.json"
    settings.write_text(json.dumps({"enabledPlugins": {"x@elsewhere": True}}))
    assert not updater.adopted(root)
    settings.write_text(json.dumps({"enabledPlugins": {"tx@claude-automata": False}}))
    assert not updater.adopted(root)
    local = tmp_path / ".claude" / "settings.local.json"
    local.write_text(json.dumps({"enabledPlugins": {"tx@claude-automata": True}}))
    assert updater.adopted(root)


def test_the_work_is_delivered_with_the_command(monkeypatch, capsys):
    """The instruction rides the expansion a person typed: the whole
    convergence where the repository adopted the plugins, the machine alone
    where it did not."""

    def typed(here: bool) -> str:
        monkeypatch.setattr(
            updater, "repository", lambda project_dir: ("/work", "/work")
        )
        monkeypatch.setattr(updater, "adopted", lambda root: here)
        event = {"command_name": updater.UPDATE_COMMAND, "cwd": "/work"}
        monkeypatch.setattr(updater.sys, "stdin", io.StringIO(json.dumps(event)))
        updater.update_command()
        delivered = json.loads(capsys.readouterr().out)["hookSpecificOutput"]
        assert delivered["hookEventName"] == "UserPromptExpansion"
        return delivered["additionalContext"]

    assert updater.INSTALL_DOC in typed(True) and "latest init" in typed(True)
    assert "latest update" in typed(False) and updater.INSTALL_DOC not in typed(False)
