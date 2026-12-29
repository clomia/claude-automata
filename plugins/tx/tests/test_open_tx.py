import sys

import pytest
from conftest import run

from src import open_tx


def invoke(monkeypatch, slug: str) -> None:
    monkeypatch.setattr(sys, "argv", ["open-tx", slug])
    open_tx.main()


def test_cuts_branch_from_origin_base(gitrepo, tmp_path, monkeypatch, capsys):
    origin = tmp_path / "origin.git"
    run(gitrepo, "clone", "-q", "--bare", ".", str(origin))
    run(gitrepo, "remote", "add", "origin", str(origin))
    invoke(monkeypatch, "my-slug")
    assert "tx-my-slug cut from origin/" in capsys.readouterr().out
    assert run(gitrepo, "rev-parse", "--abbrev-ref", "HEAD") == "tx-my-slug"

    run(gitrepo, "config", "branch.tx-my-slug.txparked", "true")
    run(gitrepo, "switch", "-q", "main")
    invoke(monkeypatch, "another")
    assert "Parked, not landed: tx-my-slug." in capsys.readouterr().out


@pytest.mark.parametrize(
    ("start", "own_commit", "refusal"),
    [
        (("--detach",), False, None),
        (("-b", "worktree-fresh"), False, None),
        (("-b", "feature"), True, "holds commits the base 'main' does not"),
        (("-b", "tx-other"), False, "'tx-other' is still open"),
    ],
    ids=["detached", "fresh-branch", "own-work", "open-transaction"],
)
def test_a_linked_worktree_opens_where_nothing_is_left_behind(
    gitrepo, tmp_path, monkeypatch, capsys, start, own_commit, refusal
):
    """git gives the base branch to one worktree at a time, so the others stand
    detached or on a branch of their own.  Each opens as the base does while it
    holds nothing the base lacks; the worktree with the base never moves."""
    origin = tmp_path / "origin.git"
    run(gitrepo, "clone", "-q", "--bare", ".", str(origin))
    run(gitrepo, "remote", "add", "origin", str(origin))
    linked = tmp_path / "linked"
    run(gitrepo, "worktree", "add", "-q", *start, str(linked), "origin/main")
    if own_commit:
        run(linked, "commit", "-q", "--allow-empty", "-m", "own")
    monkeypatch.chdir(linked)
    before = run(linked, "rev-parse", "--abbrev-ref", "HEAD")
    if refusal is None:
        invoke(monkeypatch, "my-slug")
        assert run(linked, "rev-parse", "--abbrev-ref", "HEAD") == "tx-my-slug"
    else:
        with pytest.raises(SystemExit) as exc:
            invoke(monkeypatch, "my-slug")
        assert exc.value.code == 1
        assert refusal in capsys.readouterr().err
        assert run(linked, "rev-parse", "--abbrev-ref", "HEAD") == before
    assert run(gitrepo, "rev-parse", "--abbrev-ref", "HEAD") == "main"


def test_refuses_dirty_tree(gitrepo, monkeypatch, capsys):
    (gitrepo / "tracked.txt").write_text("dirty")
    with pytest.raises(SystemExit) as exc:
        invoke(monkeypatch, "my-slug")
    assert exc.value.code == 1
    assert "not clean" in capsys.readouterr().err


@pytest.mark.parametrize("slug", ["Bad_Slug", "2fa-support"])
def test_rejects_bad_slug(slug, monkeypatch, capsys):
    with pytest.raises(SystemExit) as exc:
        invoke(monkeypatch, slug)
    assert exc.value.code == 1
    assert "usage: open-tx" in capsys.readouterr().err
