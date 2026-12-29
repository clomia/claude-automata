import io
from datetime import datetime

from conftest import make_origin_ahead, run

from src import state


def feed(monkeypatch, raw: str = "") -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO(raw))


def test_a_start_leaves_to_the_guards_what_they_say(gitrepo):
    """A session that changes nothing is asked for nothing."""
    run(gitrepo, "checkout", "-q", "-b", "tx-parked")
    run(gitrepo, "config", "branch.tx-parked.txparked", "true")
    assert state.build_messages("tx-parked", "main", paused=False) == []
    run(gitrepo, "checkout", "-q", "main")
    assert state.build_messages("main", "main", paused=False) == []


def test_clean_tx_branch_has_no_messages(gitrepo):
    run(gitrepo, "checkout", "-q", "-b", "tx-solo")
    assert state.build_messages("tx-solo", "main", paused=False) == []


def test_base_ahead_message_on_tx_branch(gitrepo):
    run(gitrepo, "checkout", "-q", "-b", "tx-work")
    make_origin_ahead(gitrepo, "main", 2)
    joined = "\n".join(state.build_messages("tx-work", "main", paused=False))
    assert "2 PR(s) ahead" in joined


def test_pause_silences_only_the_ahead_warning(gitrepo):
    """Paused: the ahead nudge is replaced by the pause reminder."""
    run(gitrepo, "checkout", "-q", "-b", "tx-work")
    make_origin_ahead(gitrepo, "main", 2)
    joined = "\n".join(state.build_messages("tx-work", "main", paused=True))
    assert "ahead" not in joined
    assert "/tx:git-sync-on" in joined


def test_mid_rebase_warns_resume_instead_of_generic_rebase(gitrepo):
    """Detached mid-rebase: one resume warning, never the fetch-and-rebase
    prescription (which would die on the existing rebase-merge directory)."""
    run(gitrepo, "checkout", "-q", "--detach")
    marker = gitrepo / ".git" / "rebase-merge"
    marker.mkdir()
    (marker / "head-name").write_text("refs/heads/tx-demo")
    make_origin_ahead(gitrepo, "main", 2)
    messages = state.build_messages("HEAD", "main", paused=False)
    assert len(messages) == 1
    assert "rebase" in messages[0] and "tx-demo" in messages[0]
    assert state.rebase_cmd("main") not in messages[0]


def test_plain_detached_suppresses_prescriptions(gitrepo):
    run(gitrepo, "checkout", "-q", "--detach")
    make_origin_ahead(gitrepo, "main", 2)
    assert state.build_messages("HEAD", "main", paused=False) == []


def test_tx_open_time_parses_reflog(gitrepo):
    assert isinstance(state.tx_open_time("main"), datetime)


def test_warns_when_base_unresolvable_with_origin(gitrepo, monkeypatch, capsys):
    """origin exists but its default branch cannot be resolved -> actionable warn."""
    run(gitrepo, "symbolic-ref", "--delete", "refs/remotes/origin/HEAD")
    run(gitrepo, "remote", "add", "origin", str(gitrepo / "nonexistent.git"))
    feed(monkeypatch)
    state.main()
    assert "git remote set-head origin --auto" in capsys.readouterr().out


def test_silent_without_origin_remote(gitrepo, monkeypatch, capsys):
    """No origin remote -> tx does not apply -> no output at all, even paused."""
    run(gitrepo, "symbolic-ref", "--delete", "refs/remotes/origin/HEAD")
    (gitrepo / ".git" / "tx-pause").touch()
    feed(monkeypatch)
    state.main()
    assert capsys.readouterr().out == ""


def test_a_subagents_compaction_is_not_answered(gitrepo, monkeypatch, capsys):
    """SessionStart(compact) also fires when a subagent compacts, carrying its
    agent_id.  The branch is the main agent's to keep: a worker told to rebase
    or to open a transaction would act on it in the middle of a round."""
    run(gitrepo, "symbolic-ref", "--delete", "refs/remotes/origin/HEAD")
    run(gitrepo, "remote", "add", "origin", str(gitrepo / "nonexistent.git"))
    main_event = '{"hook_event_name": "SessionStart", "source": "compact"}'
    feed(monkeypatch, main_event)
    state.main()
    assert "[branch-state-warn]" in capsys.readouterr().out
    feed(monkeypatch, main_event[:-1] + ', "agent_id": "a1", "agent_type": "worker"}')
    state.main()
    assert capsys.readouterr().out == ""
