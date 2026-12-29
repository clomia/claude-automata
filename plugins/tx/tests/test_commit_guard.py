import io
import json
import sys

import pytest
from conftest import run

from src import commit_guard


def feed(monkeypatch, repo, command: str) -> None:
    payload = {"tool_input": {"command": command}, "cwd": str(repo)}
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))


def test_a_commits_directory_is_told_where_the_command_writes_it_out():
    """And only there: what a shell would have to work out first yields nothing."""
    for command, places in {
        "git commit -m x": ["/w"],
        "git add -A && git commit -m x": ["/w"],
        "GIT_TRACE=1 git -c user.name=t commit": ["/w"],
        "echo hi & git commit": ["/w"],
        "git -C /y commit -m x": ["/y"],
        "git -C '/a b' commit": ["/a b"],
        "cd /x && git commit -m y": ["/x"],
        "cd sub; cd deeper; git commit": ["/w/sub/deeper"],
        'pushd "/a b"; git -C c commit': ["/a b/c"],
        "cd $DIR && git -C /y commit": ["/y"],
        "git commit -m y && cd /x": ["/w"],
        'git commit -m "a && b"': ["/w"],
        "cat <<EOF\ngit commit\nEOF\ngit commit -m real": ["/w"],
        "git " + "-c k=v " * 200 + "commit": ["/w"],
        "cd $DIR && git commit": [],
        "cd $(mktemp -d); git commit": [],
        "cd - && git commit": [],
        "(cd /x && ls) && git commit": [],
        "git -C $DIR commit": [],
        'echo "x && git commit"': [],
        "git log && ls": [],
        "cat > f <<'EOF'\ngit commit -m x\nEOF": [],
        "git " + "--verbose " * 200 + "status": [],
        "git --opt val commit": [],
    }.items():
        found = commit_guard.commit_targets(command, "/w")
        assert [str(place) for place in found] == places, command[:60]


def test_block_commit_on_base(gitrepo, monkeypatch):
    feed(monkeypatch, gitrepo, "git commit -m msg")
    with pytest.raises(SystemExit) as exc:
        commit_guard.main()
    assert exc.value.code == 2


def test_allow_commit_on_tx_branch(gitrepo, monkeypatch):
    run(gitrepo, "checkout", "-q", "-b", "tx-work")
    feed(monkeypatch, gitrepo, "git commit -m msg")
    assert commit_guard.main() is None


def test_block_commit_on_parked_transaction(gitrepo, monkeypatch, capsys):
    run(gitrepo, "checkout", "-q", "-b", "tx-work")
    run(gitrepo, "config", "branch.tx-work.txparked", "true")
    feed(monkeypatch, gitrepo, "git commit -m msg")
    with pytest.raises(SystemExit) as exc:
        commit_guard.main()
    assert exc.value.code == 2 and "parked" in capsys.readouterr().err


def test_allow_non_commit_command(gitrepo, monkeypatch):
    feed(monkeypatch, gitrepo, "ls -la && git status")
    assert commit_guard.main() is None


def test_allow_commit_quoted_as_string(gitrepo, monkeypatch):
    feed(monkeypatch, gitrepo, 'echo "git commit"')
    assert commit_guard.main() is None


def test_allow_heredoc_body_on_base(gitrepo, monkeypatch):
    feed(monkeypatch, gitrepo, "cat > note.md <<'EOF'\nrun git commit here\nEOF")
    assert commit_guard.main() is None


def test_a_cd_is_followed_to_the_base(gitrepo, tmp_path, monkeypatch):
    for command in (f"cd {gitrepo} && git commit -m x", f"git -C {gitrepo} commit"):
        feed(monkeypatch, tmp_path, command)
        with pytest.raises(SystemExit) as exc:
            commit_guard.main()
        assert exc.value.code == 2


def test_allow_commit_in_other_repo(gitrepo, tmp_path, monkeypatch):
    """`-C <other repo>` passes even on the base branch name — scratch
    repositories are working memory, told apart by git-common-dir."""
    other = tmp_path / "scratch"
    other.mkdir()
    run(other, "init", "-q", "-b", "main")
    run(other, "config", "user.email", "t@example.com")
    run(other, "config", "user.name", "tester")
    run(other, "commit", "-q", "--allow-empty", "-m", "init")
    feed(monkeypatch, gitrepo, f"git -C {other} commit -m msg")
    assert commit_guard.main() is None


def test_block_commit_in_linked_worktree(gitrepo, tmp_path, monkeypatch):
    """A linked worktree shares the git common dir — the base branch checked
    out there is still this repository's base."""
    worktree = tmp_path / "wt"
    run(gitrepo, "worktree", "add", "--force", str(worktree), "main")
    feed(monkeypatch, gitrepo, f"git -C {worktree} commit -m msg")
    with pytest.raises(SystemExit) as exc:
        commit_guard.main()
    assert exc.value.code == 2


def test_a_target_that_cannot_be_told_passes(gitrepo, monkeypatch):
    """The server's rules and `open-tx` stand behind the guard; a refusal that is only
    a doubt costs a request each time."""
    for command in ("git -C /no/such/dir commit", "cd $(mktemp -d) && git commit"):
        feed(monkeypatch, gitrepo, command)
        assert commit_guard.main() is None


def test_no_guard_without_origin_head(gitrepo, monkeypatch):
    """An unresolvable base (no GitHub default branch mirror) disables the guard."""
    run(gitrepo, "symbolic-ref", "--delete", "refs/remotes/origin/HEAD")
    feed(monkeypatch, gitrepo, "git commit -m msg")
    assert commit_guard.main() is None


def test_base_deny_reason(gitrepo, monkeypatch, capsys):
    feed(monkeypatch, gitrepo, "git commit -m y")
    with pytest.raises(SystemExit) as exc:
        commit_guard.main()
    assert exc.value.code == 2
    assert "protected" in capsys.readouterr().err
