import sys

import pytest

from claude_automata import provision


def test_present_tools_are_ok(monkeypatch):
    monkeypatch.setattr(provision.shutil, "which", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(provision, "node_version", lambda node: (26, 0))
    assert provision.ensure_gh().status == "ok"
    assert provision.ensure_node().status == "ok"
    assert provision.ensure_repomix().status == "ok"


def test_node_below_floor_is_replaced(monkeypatch, tmp_path):
    # The floor is the newest LTS line: an LTS one line older is replaced too.
    monkeypatch.setattr(provision.shutil, "which", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(provision, "node_version", lambda node: (24, 23))
    monkeypatch.setattr(provision, "latest_node_lts", lambda: "v26.14.0")
    monkeypatch.setattr(provision, "extract", lambda url, into: tmp_path)
    monkeypatch.setattr(provision, "link", lambda binary, name: None)
    outcome = provision.ensure_node()
    assert outcome.status == "installed"
    assert "v24.23 on PATH is below 26" in outcome.note


def test_npm_env_prefers_local_bin():
    assert provision.npm_env()["PATH"].startswith(str(provision.LOCAL_BIN))


def test_repomix_installs_into_user_area_prefix(monkeypatch):
    # npm must be a path that exists on any machine — the implementation checks it.
    monkeypatch.setattr(
        provision.shutil,
        "which",
        lambda name: None if name == "repomix" else sys.executable,
    )
    commands = []

    def record(cmd, **kwargs):
        commands.append(cmd)

        class Done:
            stdout = ""

        return Done()

    monkeypatch.setattr(provision.subprocess, "run", record)
    monkeypatch.setattr(provision, "link", lambda binary, name: None)
    outcome = provision.ensure_repomix()
    assert outcome.status == "installed"
    install = commands[0]
    assert "--prefix" in install
    assert install[install.index("--prefix") + 1] == str(provision.SHARE / "npm")


def test_asset_names_match_official_distributions():
    assert (
        provision.gh_asset("linux", "x64", "2.62.0") == "gh_2.62.0_linux_amd64.tar.gz"
    )
    assert (
        provision.gh_asset("darwin", "arm64", "2.62.0") == "gh_2.62.0_macOS_arm64.zip"
    )
    assert (
        provision.node_asset("linux", "x64", "v22.17.0")
        == "node-v22.17.0-linux-x64.tar.gz"
    )
    assert (
        provision.node_asset("darwin", "arm64", "v22.17.0")
        == "node-v22.17.0-darwin-arm64.tar.gz"
    )


def test_unsupported_platform_fails_with_guidance(monkeypatch):
    monkeypatch.setattr(provision.shutil, "which", lambda name: None)
    monkeypatch.setattr(provision, "target", lambda: None)
    for outcome in (provision.ensure_gh(), provision.ensure_node()):
        assert outcome.status == "failed"
        assert "manually" in outcome.note


def test_pick_lts_takes_newest_lts_at_or_above_the_floor():
    releases = [
        {"version": "v27.1.0", "lts": False},
        {"version": "v26.14.0", "lts": "Lithium"},
        {"version": "v24.23.0", "lts": "Krypton"},
    ]
    assert provision.pick_lts(releases) == "v26.14.0"
    with pytest.raises(LookupError):
        provision.pick_lts([{"version": "v24.23.0", "lts": "Krypton"}])


@pytest.mark.parametrize(
    ("found", "status", "said", "installs"),
    [
        ([("3.15.2", "final")], "ok", "3.15.2", 0),
        ([("3.15.0b1", "beta"), ("3.15.2", "final")], "ok", "3.15.2", 1),
        ([("3.15.0b1", "beta"), ("3.15.0b1", "beta")], "failed", "uv self update", 1),
    ],
)
def test_python_is_the_final_release_the_runners_get(
    monkeypatch, found, status, said, installs
):
    """A pre-release left by an outdated uv stays uv's pick until a final
    release stands beside it: init installs one, and only a uv that still
    cannot is reported — with a remedy that works."""
    monkeypatch.setattr(provision.shutil, "which", lambda name: f"/usr/bin/{name}")
    answers = iter(found)
    monkeypatch.setattr(provision, "runner_python", lambda uv: next(answers))
    installed = []
    monkeypatch.setattr(
        provision.subprocess, "run", lambda cmd, **kwargs: installed.append(cmd)
    )
    outcome = provision.ensure_python()
    assert (outcome.status, len(installed)) == (status, installs)
    assert said in outcome.note
