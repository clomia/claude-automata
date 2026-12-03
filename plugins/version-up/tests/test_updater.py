"""Tests for the marketplace-wide updater — version math, both version readers,
and the end-to-end emit/cooldown/clear behavior of the hook entry point."""

import io
import json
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


def cli_result(payload: object, returncode: int = 0) -> SimpleNamespace:
    return SimpleNamespace(returncode=returncode, stdout=json.dumps(payload))


def test_versions_come_from_the_sessions_plugins_and_keep_the_oldest(monkeypatch):
    here = "/work/here"
    listing = [
        {
            "id": "ploop@claude-automata",
            "version": "0.5.0",
            "enabled": True,
            "scope": "local",
            "projectPath": here,
        },
        {
            "id": "ploop@claude-automata",
            "version": "0.4.0",
            "enabled": True,
            "scope": "project",
            "projectPath": "/work/./here",
        },
        {
            "id": "ploop@claude-automata",
            "version": "0.1.0",
            "enabled": True,
            "scope": "project",
            "projectPath": "/work/elsewhere",
        },
        {
            "id": "user@claude-automata",
            "version": "2.0.0",
            "enabled": True,
            "scope": "user",
            "projectPath": None,
        },
        {
            "id": "managed@claude-automata",
            "version": "3.0.0",
            "enabled": True,
            "scope": "managed",
            "projectPath": None,
        },
        {
            "id": "off@claude-automata",
            "version": "1.0.0",
            "enabled": False,
            "scope": "local",
            "projectPath": here,
        },
        {
            "id": "other@another-market",
            "version": "1.0.0",
            "enabled": True,
            "scope": "local",
            "projectPath": here,
        },
        {
            "id": "raw@claude-automata",
            "version": "unknown",
            "enabled": True,
            "scope": "local",
            "projectPath": here,
        },
    ]
    monkeypatch.setattr(updater.subprocess, "run", lambda *a, **k: cli_result(listing))
    assert updater.versions_of(updater.session_plugins(here)) == {
        "ploop": "0.4.0",
        "user": "2.0.0",
        "managed": "3.0.0",
        "raw": "unknown",
    }


def test_session_project_prefers_env_over_payload_cwd(monkeypatch):
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    assert updater.session_project({"cwd": "/p"}) == "/p"
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", "/env")
    assert updater.session_project({"cwd": "/p"}) == "/env"
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    assert updater.session_project({}) is None


def test_no_plugins_when_the_cli_fails(monkeypatch):
    monkeypatch.setattr(
        updater.subprocess, "run", lambda *a, **k: cli_result([], returncode=1)
    )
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


def plugin_row(changed: str) -> dict:
    return {
        "id": "tx@claude-automata",
        "version": "1.0.0",
        "enabled": True,
        "scope": "user",
        "lastUpdated": changed,
    }


def test_a_repository_behind_its_plugins_is_unconverged(tmp_path, monkeypatch):
    """`init` records when it converged a repository on this machine.  A plugin
    changed after that — or no record at all — is a repository to converge;
    what cannot be read says nothing."""
    record = tmp_path / "converged.json"
    monkeypatch.setattr(updater, "CONVERGED", record)
    monkeypatch.setattr(updater, "repository", lambda project_dir: "/work/here")
    plugins = [plugin_row("2026-12-03T03:22:29.736Z")]

    assert updater.unconverged(plugins, "/work/here")  # never converged
    record.write_text(json.dumps({"/work/here": "2026-12-01T00:00:00+00:00"}))
    assert updater.unconverged(plugins, "/work/here")  # converged before the change
    record.write_text(json.dumps({"/work/here": "2026-12-03T04:00:00+00:00"}))
    assert not updater.unconverged(plugins, "/work/here")
    record.write_text(json.dumps({"/work/elsewhere": "2026-12-03T04:00:00+00:00"}))
    assert updater.unconverged(plugins, "/work/here")  # another repository's record

    assert not updater.unconverged([plugin_row("not a time")], "/work/here")
    monkeypatch.setattr(updater, "repository", lambda project_dir: None)
    assert not updater.unconverged(plugins, "/work/here")


def test_a_start_says_what_is_behind_to_the_person_and_to_the_agent(
    tmp_path, monkeypatch, capsys
):
    """Behind the published versions, or only behind its own plugins, the
    installation is brought up to date by one piece of work: the person's
    line names its command, the agent is told in words — to say it once, do
    it on the user's word, and leave it in an unattended run.  An
    installation that is current starts in silence."""
    monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(tmp_path / "data"))
    monkeypatch.setattr(updater, "CONVERGED", tmp_path / "converged.json")
    monkeypatch.setattr(updater, "repository", lambda project_dir: "/work")
    monkeypatch.setattr(
        updater, "session_plugins", lambda project: [plugin_row("2026-12-03T03:00:00Z")]
    )

    def start(published: str) -> dict:
        monkeypatch.setattr(updater, "fetch_remote_versions", lambda: {"tx": published})
        monkeypatch.setattr(updater.sys, "stdin", io.StringIO("{}"))
        (tmp_path / "data" / updater.CACHE_FILENAME).unlink(missing_ok=True)
        updater.check_for_update()
        out = capsys.readouterr().out
        return json.loads(out) if out else {}

    for published, said in (("1.1.0", "[tx 1.0.0 > 1.1.0]"), ("1.0.0", "converged")):
        told = start(published)
        context = told["hookSpecificOutput"]["additionalContext"]
        assert said in told["systemMessage"] and said in context
        assert told["systemMessage"].endswith(f"/{updater.UPDATE_COMMAND}")
        assert told["hookSpecificOutput"]["hookEventName"] == "SessionStart"
        for part in ("once the user agrees", "unattended", updater.INSTALL_DOC):
            assert part in context
    (tmp_path / "converged.json").write_text(
        json.dumps({"/work": "2026-12-03T05:00:00+00:00"})
    )
    assert start("1.0.0") == {}


def test_the_work_is_delivered_with_the_command(monkeypatch, capsys):
    """The instruction rides the expansion a person typed, and names the one
    definition of the installed state."""
    event = {"command_name": updater.UPDATE_COMMAND}
    monkeypatch.setattr(updater.sys, "stdin", io.StringIO(json.dumps(event)))
    updater.update_command()
    delivered = json.loads(capsys.readouterr().out)["hookSpecificOutput"]
    assert delivered["hookEventName"] == "UserPromptExpansion"
    assert updater.INSTALL_DOC in delivered["additionalContext"]
