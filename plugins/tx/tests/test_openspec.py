import os
import re
import subprocess
from pathlib import Path

import pytest

from src import openspec

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
SEED_WORKFLOW = PLUGIN_ROOT / "references" / "memory-check.yml"
PIN_RE = re.compile(r"@fission-ai/openspec@(\d+\.\d+\.\d+)")


def test_seed_workflow_pin_matches_src_pin():
    """The one unavoidable pin copy (the seeded workflow) cannot drift from PIN."""
    pins = set(PIN_RE.findall(SEED_WORKFLOW.read_text(encoding="utf-8")))
    assert pins == {openspec.PIN}


def test_repo_workflow_is_byte_identical_to_seed_copy():
    deployed = PLUGIN_ROOT.parents[1] / ".github" / "workflows" / "memory-check.yml"
    if not deployed.exists():
        pytest.skip("repo-root workflow not deployed yet")
    assert deployed.read_bytes() == SEED_WORKFLOW.read_bytes()


def test_main_outside_git_repo_exits_loud(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as excinfo:
        openspec.main()
    assert excinfo.value.code == 1
    assert "git repository" in capsys.readouterr().err


def test_main_without_scaffold_exits_loud_with_toplevel(gitrepo, capsys):
    with pytest.raises(SystemExit) as excinfo:
        openspec.main()
    assert excinfo.value.code == 1
    err = capsys.readouterr().err
    assert "no openspec scaffold" in err
    assert str(gitrepo.resolve()) in err


def test_main_anchors_exec_at_toplevel(gitrepo, monkeypatch):
    (gitrepo / "openspec").mkdir()
    (gitrepo / "openspec" / "config.yaml").write_text("schema: spec-driven\n")
    subdir = gitrepo / "sub"
    subdir.mkdir()
    monkeypatch.chdir(subdir)
    seen = {}

    def capture(file, args):
        seen["cwd"] = os.getcwd()

    monkeypatch.setattr(os, "execvp", capture)
    openspec.main()
    assert seen["cwd"] == str(gitrepo.resolve())


@pytest.mark.parametrize("asked", [True, False])
def test_archiving_takes_out_what_the_base_has_where_asked(
    gitrepo, tmp_path, monkeypatch, capsys, asked
):
    """The transaction's own archived changes stay, and so does a kept placeholder."""

    def run(*args):
        subprocess.run(["git", "-C", str(gitrepo), *args], check=True)

    def archived(name):
        paper = gitrepo / openspec.ARCHIVE / name / "design.md"
        paper.parent.mkdir(parents=True)
        paper.write_text("why\n")
        run("add", "-A")
        run("commit", "-q", "-m", name)

    (gitrepo / "openspec").mkdir()
    (gitrepo / "openspec/config.yaml").write_text("schema: spec-driven\n")
    archived("2020-01-01-old [draft]")
    (gitrepo / openspec.ARCHIVE / ".gitkeep").touch()
    archived("2020-01-02-old")
    run("clone", "-q", "--bare", ".", str(tmp_path / "origin.git"))
    run("remote", "add", "origin", str(tmp_path / "origin.git"))
    run("fetch", "-q", "origin")
    run("remote", "set-head", "origin", "main")
    monkeypatch.setattr(os, "execvp", lambda *_: None)
    monkeypatch.setattr("sys.argv", ["openspec", "archive", "now", "--yes"])
    monkeypatch.setenv("TX_CLEAR_ARCHIVE", "1" if asked else "")
    everything = sorted(p.name for p in (gitrepo / openspec.ARCHIVE).iterdir())

    openspec.main()  # on the base: nothing to do there
    assert sorted(p.name for p in (gitrepo / openspec.ARCHIVE).iterdir()) == everything

    run("switch", "-q", "-c", "tx-x")
    archived("2020-01-03-parked-below")
    openspec.main()
    left = sorted(p.name for p in (gitrepo / openspec.ARCHIVE).iterdir())
    own = ".gitkeep", "2020-01-03-parked-below"
    assert left == (sorted(own) if asked else sorted((*everything, own[1])))
    assert ("2 landed change(s)" in capsys.readouterr().err) is asked
