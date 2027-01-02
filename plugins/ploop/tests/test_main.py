"""The hook entry points, driven by the events the harness sends them."""

import io
import json
import os
import subprocess
import time
from pathlib import Path
from typing import ClassVar

import pytest

from src.main import (
    HEARTBEAT_NOTICE,
    HEARTBEAT_SECONDS,
    PLAN_MODE_DENIAL,
    QUESTION_DENIAL,
    QUIET_SECONDS,
    amend_anchor,
    awaits_background,
    compact_at_rest,
    compact_note,
    end,
    guard,
    heartbeat_arm,
    heartbeat_fire,
    launch,
    off_command,
    on_command,
    post_tool_batch,
    prepare_command,
    reanchor,
    rebalance_command,
    remember,
    resumed,
    stop,
)
from src.prompt import format_memory_notice
from src.state import DUE, Workspace

ANCHOR = "answer what arrives"

# What a stop's input shows of the two things that start a session's next turn.
MONITOR = {"id": "m1", "type": "monitor", "status": "running", "command": "tail -F x"}
WAKEUP = {"id": "c1", "schedule": "3 9 * * *", "recurring": False, "prompt": "look"}


def addresses(session_id):
    """The two address lines every delivery carries — the memory, then the queue."""
    ws = Workspace.from_env(session_id)
    return format_memory_notice(ws.memory_path, ws.candidates_path)


def make_stdin(*, session_id="s1", transcript_path="/t.jsonl", background_tasks=None):
    event = {"session_id": session_id, "transcript_path": transcript_path}
    if background_tasks is not None:
        event["background_tasks"] = background_tasks
    return json.dumps(event)


def arrange(tmp_path, monkeypatch, stdin):
    monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(tmp_path))
    monkeypatch.setattr("sys.stdin", io.StringIO(stdin))


def arrange_anchor(tmp_path, monkeypatch, *, anchor=ANCHOR, session_id="s1"):
    """A loop as its launch leaves it, but for a tool batch from before."""
    marker = tmp_path / f"{session_id}_tool_batch"
    marker.touch()
    os.utime(marker, (time.time() - 3600, time.time() - 3600))
    (tmp_path / f"{session_id}_active").touch()
    (tmp_path / f"{session_id}_anchor.md").write_text(anchor)
    (tmp_path / f"{session_id}_loop.log").write_text(f"[[ ANCHOR ]]\n\n{anchor}\n\n")
    arrange(tmp_path, monkeypatch, make_stdin(session_id=session_id))


# ── stop ──


class TestStop:
    EVENT: ClassVar = {"session_id": "s1", "transcript_path": "/t.jsonl"}

    def test_a_session_without_a_loop_and_an_event_it_cannot_read_pass(
        self, tmp_path, monkeypatch, capsys
    ):
        monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(tmp_path))
        assert run_hook(stop, monkeypatch, capsys, **self.EVENT) == (0, "", "")
        monkeypatch.setattr("sys.stdin", io.StringIO("not json"))
        with pytest.raises(SystemExit) as exc:
            stop()
        assert exc.value.code == 0

    def test_a_loop_nothing_would_wake_is_held_at_every_stop(
        self, tmp_path, monkeypatch, capsys
    ):
        """Whatever its anchor declares: the keys that once chose a kind of loop are
        words now."""
        for keys in ("", "end: own\n", "end: own\nrest: own\n", "deadline: soon\n"):
            anchor = f"---\n{keys}---\n\nbuild the thing" if keys else "build the thing"
            arrange_anchor(tmp_path, monkeypatch, anchor=anchor)
            waiting = [{"type": "subagent", "status": "running"}]
            for background in (waiting, [], None, []):
                event = {**self.EVENT, "background_tasks": background}
                code, _, err = run_hook(stop, monkeypatch, capsys, **event)
                if background is waiting:
                    assert (code, err) == (0, "")
                    continue
                assert code == 2 and "Re-read your anchor and hold your state" in err
                assert err.startswith(f"It is {time.strftime('%Y-%m-%d')} ")
                assert "nothing alive would" in err and addresses("s1") in err
                assert f'end --data-dir "{tmp_path}" --session "s1"' in err
            assert (tmp_path / "s1_active").exists()

    def test_the_gate_holds_for_what_returns_by_itself(self):
        """Decision 16's rule on the documented task types: a subagent, a
        workflow, an MCP task and a running shell wake the session when they
        end; a monitor's watch, a teammate, a cloud session and a shell past
        running promise no return and hold no stop."""

        def held(*tasks):
            return awaits_background({"background_tasks": list(tasks)})

        for kind in ("subagent", "workflow", "MCP task"):
            assert held({"type": kind})
        assert held({"type": "shell"}) and held({"type": "shell", "status": "running"})
        for task in (
            {"type": "monitor"},
            {"type": "teammate"},
            {"type": "cloud session"},
            {"type": "shell", "status": "completed"},
        ):
            assert not held(task)
        assert not awaits_background({})

    def test_the_main_agent_ends_a_loop_that_is_done(
        self, tmp_path, monkeypatch, capsys
    ):
        """By the command the hold carries. The next stop passes, a person can take the
        loop up again, and a session without one is told so."""
        arrange_anchor(tmp_path, monkeypatch)
        ws = Workspace.from_env("s1")
        ws.memory_path.mkdir()
        ws.candidates_path.write_text("a fact to promote")
        argv = ["end", "--data-dir", str(tmp_path), "--session", "s1"]
        monkeypatch.setattr("sys.argv", argv)
        assert "Report to the user" in (said := run_hook(end, monkeypatch, capsys)[1])
        assert str(ws.candidates_path) in said
        assert run_hook(stop, monkeypatch, capsys, **self.EVENT) == (0, "", "")
        assert run_hook(end, monkeypatch, capsys)[0] == 1

        satisfy_prerequisites(tmp_path, monkeypatch)
        event = {"command_name": "ploop:on", "permission_mode": "bypassPermissions"}
        run_hook(on_command, monkeypatch, capsys, session_id="s1", **event)
        assert run_hook(stop, monkeypatch, capsys, **self.EVENT)[0] == 2


class TestRest:
    EVENT: ClassVar = {"session_id": "s1", "transcript_path": "/t.jsonl"}

    def launch_state(self, tmp_path, monkeypatch, anchor=ANCHOR):
        """A loop as its launch leaves it: no tool batch seen, nothing asked."""
        arrange_anchor(tmp_path, monkeypatch, anchor=anchor)
        (tmp_path / "s1_tool_batch").unlink()

    def turn_ends(self, monkeypatch, capsys, *, tools_of=None, background=(MONITOR,)):
        """One turn from its opening to its end: what the stop answers, and what
        the heartbeat hook beside it hands the runner."""
        Workspace.from_env("s1").turn_path.touch()
        if tools_of is not None:
            who = {"agent_id": "a1"} if tools_of == "a subagent" else {}
            run_hook(post_tool_batch, monkeypatch, capsys, **self.EVENT, **who)
        event = {**self.EVENT, "background_tasks": list(background)}
        code, out, err = run_hook(stop, monkeypatch, capsys, **event)
        assert out == "" and bool(err) is (code == 2)
        handoff = run_hook(heartbeat_arm, monkeypatch, capsys, **event)[1].split()
        return code, handoff

    def fires(self, monkeypatch, capsys, handoff):
        monkeypatch.setattr("sys.argv", ["heartbeat-fire", *handoff[:2]])
        return run_hook(heartbeat_fire, monkeypatch, capsys)

    def test_work_is_asked_about_once_when_silence_falls(
        self, tmp_path, monkeypatch, capsys
    ):
        """One session's day beside a living monitor.  No stop after work is
        held: the question waits out a silence on a timer of its own, each turn
        end begins the wait anew, and a turn that did nothing since the question
        owes none.  Only a loop launched or resumed that did nothing is asked at
        its stop."""
        self.launch_state(tmp_path, monkeypatch)

        def turn_ends(**turn):
            return self.turn_ends(monkeypatch, capsys, **turn)

        def fires(handoff):
            return self.fires(monkeypatch, capsys, handoff)

        assert turn_ends() == (2, [])  # launched, and nothing done
        assert turn_ends() == (0, [])  # its answer, or an event that asked nothing

        code, first = turn_ends(tools_of="main")
        assert (code, first[2]) == (0, str(QUIET_SECONDS))
        code, second = turn_ends(tools_of="main")  # another event, close behind
        code, last = turn_ends()  # one that needed no tool: still owed
        assert (code, last[2]) == (0, str(QUIET_SECONDS))
        assert fires(first) == fires(second) == (0, "", "")
        code, _, err = fires(last)
        assert code == 2 and "Re-read your anchor" in err
        assert "answer without a tool call: the loop rests" in err
        assert turn_ends() == (0, [])  # one question for them all

        worker = {"type": "subagent", "status": "running"}
        code, handoff = turn_ends(tools_of="main", background=(MONITOR, worker))
        assert (code, handoff[2]) == (0, str(HEARTBEAT_SECONDS))
        code, handoff = turn_ends(tools_of="a subagent")  # its result is in
        assert (code, handoff[2]) == (0, str(QUIET_SECONDS))
        assert fires(handoff)[0] == 2
        assert turn_ends(tools_of="a subagent") == (0, [])

        assert turn_ends(tools_of="main")[0] == 0
        satisfy_prerequisites(tmp_path, monkeypatch)
        later = time.time() + 5
        run_hook(
            on_command,
            monkeypatch,
            capsys,
            session_id="s1",
            command_name="ploop:on",
            permission_mode="bypassPermissions",
        )
        os.utime(tmp_path / "s1_active", (later, later))
        assert turn_ends() == (2, [])  # a resumed loop is called to work
        assert (tmp_path / "s1_active").exists()

    def test_a_question_never_lands_in_a_turn(self, tmp_path, monkeypatch, capsys):
        """A request sent since the timer was left stands it down, and the
        question stays owed.  Where the gauge does not run no request is known,
        and the question comes all the same."""
        self.launch_state(tmp_path, monkeypatch)
        ws = Workspace.from_env("s1")
        _, handoff = self.turn_ends(monkeypatch, capsys, tools_of="main")
        ws.turn_path.touch()
        assert self.fires(monkeypatch, capsys, handoff) == (0, "", "")
        assert not ws.asked_path.exists() and not ws.woken_path.exists()
        ws.turn_path.unlink()
        assert self.fires(monkeypatch, capsys, handoff)[0] == 2
        assert ws.woken_path.exists()  # the gauge sees to the turn

    @pytest.mark.parametrize(
        ("alive", "rests"),
        [
            ({"background_tasks": [MONITOR]}, True),
            ({"session_crons": [WAKEUP]}, True),
            ({"background_tasks": [], "session_crons": []}, False),
            ({}, False),  # the stop does not say
            ({"background_tasks": [{**MONITOR, "status": "failed"}]}, False),
        ],
        ids=["monitor", "wakeup", "nothing", "unsaid", "dead"],
    )
    def test_it_rests_only_where_something_alive_will_wake_it(
        self, tmp_path, monkeypatch, capsys, alive, rests
    ):
        """The rest and the heartbeat are two sides of one judgment: where the
        loop may rest no timer is left and the older ones are retired; everywhere
        else every stop is held and leaves its timer.  A turn the API failed always
        leaves one."""
        self.launch_state(tmp_path, monkeypatch)
        nonce_path = tmp_path / "s1_heartbeat_nonce"
        nonce_path.write_text("an older timer's")

        def beat(**event):
            handoff = run_hook(
                heartbeat_arm, monkeypatch, capsys, **self.EVENT, **alive, **event
            )[1]
            nonce = nonce_path.read_text()
            assert handoff in ("", f"s1 {nonce} {HEARTBEAT_SECONDS}")
            return nonce, bool(handoff)

        first = run_hook(stop, monkeypatch, capsys, **self.EVENT, **alive)
        second = run_hook(stop, monkeypatch, capsys, **self.EVENT, **alive)
        assert first[0] == 2
        assert second[0] == (0 if rests else 2)
        assert ("nothing alive would" in first[2]) is not rests
        assert (" end --data-dir" in first[2]) is not rests

        nonce, left_a_timer = beat(hook_event_name="Stop")
        assert nonce != "an older timer's"
        assert left_a_timer is not rests
        assert beat(hook_event_name="StopFailure")[1] is True


class TestCompactionAtRest:
    EVENT: ClassVar = {"session_id": "s1", "transcript_path": "/t.jsonl"}

    def asked(self, tmp_path, monkeypatch, capsys):
        """A loop whose context is filling, asked in a silence after work."""
        arrange_anchor(tmp_path, monkeypatch)
        ws = Workspace.from_env("s1")
        ws.full_path.write_text("72")
        ws.heartbeat_nonce_path.write_text("ask-1")
        monkeypatch.setattr("sys.argv", ["heartbeat-fire", "s1", "ask-1"])
        return ws, run_hook(heartbeat_fire, monkeypatch, capsys)[2]

    def calls(self, tmp_path, monkeypatch, capsys):
        """The main agent runs what the hold named, as one tool batch."""
        argv = ["compact-at-rest", "--data-dir", str(tmp_path), "--session", "s1"]
        monkeypatch.setattr("sys.argv", argv)
        code = 0
        try:
            compact_at_rest()
        except SystemExit as refusal:
            code = refusal.code
        capsys.readouterr()
        run_hook(post_tool_batch, monkeypatch, capsys, **self.EVENT)
        return code

    def turn_ends(self, monkeypatch, capsys, *also):
        """The stop's answer, and whether its heartbeat hook left a timer."""
        event = {**self.EVENT, "background_tasks": [MONITOR, *also]}
        code = run_hook(stop, monkeypatch, capsys, **event)[0]
        return code, bool(run_hook(heartbeat_arm, monkeypatch, capsys, **event)[1])

    def test_the_call_stands_only_as_the_turns_last_act(
        self, tmp_path, monkeypatch, capsys
    ):
        """Too early is the worse mistake: whatever comes after the call — a tool,
        work left in the background — takes it back, and the question stays owed.
        A call that stands has answered it."""
        ws, hold = self.asked(tmp_path, monkeypatch, capsys)
        assert "This context is 72% full" in hold
        assert f'compact-at-rest --data-dir "{tmp_path}" --session "s1"' in hold

        self.calls(tmp_path, monkeypatch, capsys)
        run_hook(post_tool_batch, monkeypatch, capsys, **self.EVENT)
        assert self.turn_ends(monkeypatch, capsys) == (0, True)
        assert not ws.compact_path.exists()

        self.calls(tmp_path, monkeypatch, capsys)
        worker = {"type": "subagent", "status": "running"}
        self.turn_ends(monkeypatch, capsys, worker)
        assert not ws.compact_path.exists()

        self.calls(tmp_path, monkeypatch, capsys)
        assert self.turn_ends(monkeypatch, capsys) == (0, False)
        assert ws.compact_path.read_text() == "due"  # what the gauge looks for
        run_hook(reanchor, monkeypatch, capsys, **self.EVENT, source="compact")
        assert not (ws.compact_path.exists() or ws.full_path.exists())
        assert self.turn_ends(monkeypatch, capsys) == (0, False)

    def test_only_a_loop_that_may_rest_is_offered_it(
        self, tmp_path, monkeypatch, capsys
    ):
        self.asked(tmp_path, monkeypatch, capsys)
        hold = run_hook(stop, monkeypatch, capsys, **self.EVENT)[2]
        assert "Re-read your anchor" in hold and "full" not in hold


class TestNamedMemory:
    """An anchor may name the place of its loop's memory; the page there is laid
    before the main agent wherever its context holds none of it."""

    PAGE = "what stands\n\nand what was agreed"

    def loop(self, tmp_path, monkeypatch, named):
        anchor = f"---\nmemory: {named}\n---\n\nkeep the page"
        arrange_anchor(tmp_path, monkeypatch, anchor=anchor)
        project = tmp_path / "project"
        project.mkdir(exist_ok=True)
        ws = Workspace.from_env("s1")
        ws.project_path.write_text(str(project))
        return ws, project

    def heard(self, monkeypatch, capsys, entry, **event):
        out = run_hook(entry, monkeypatch, capsys, session_id="s1", **event)[1]
        return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out else ""

    def test_the_named_place_takes_the_memorys_part_for_the_main_agent(
        self, tmp_path, monkeypatch, capsys
    ):
        """Every delivery names it — a subagent's keeps ploop's directory: a page
        laid before one agent is not written by many."""
        ws, project = self.loop(tmp_path, monkeypatch, '"notes/page.md"')
        page = project / "notes" / "page.md"
        hold = run_hook(stop, monkeypatch, capsys, session_id="s1")[2]
        assert f"Your loop memory: {page}\n" in hold
        assert f"Your candidates queue: {ws.candidates_path}" in hold
        reanchored = self.heard(monkeypatch, capsys, reanchor, source="compact")
        assert f"Your loop memory: {page}\n" in reanchored
        note = run_hook(compact_note, monkeypatch, capsys, session_id="s1")[1]
        worker = run_hook(
            compact_note, monkeypatch, capsys, session_id="s1", agent_id="a1"
        )[1]
        assert str(page) in note and str(page) not in worker
        assert str(ws.memory_path) in worker

    def test_its_text_is_laid_again_after_a_compaction(
        self, tmp_path, monkeypatch, capsys
    ):
        """Whole, or cut to what the harness lets through and said to be cut.  A
        directory, a page not written yet, a subagent and an anchor that names
        nothing get silence."""
        ws, project = self.loop(tmp_path, monkeypatch, "page.md")
        assert self.heard(monkeypatch, capsys, remember) == ""
        page = project / "page.md"
        page.write_text(self.PAGE)
        assert self.heard(monkeypatch, capsys, remember).endswith(self.PAGE)
        assert self.heard(monkeypatch, capsys, remember, agent_id="a1") == ""

        page.write_text("🚀" + "x" * 30_000)
        cut = self.heard(monkeypatch, capsys, remember)
        assert "It goes on" in cut[-60:]
        assert len(cut.encode("utf-16-le")) == 2 * 10_000  # as the harness counts

        for anchor in (f"---\nmemory: {project}\n---\nbuild", "build the thing"):
            ws.anchor_path.write_text(anchor)
            assert self.heard(monkeypatch, capsys, remember) == ""

    def test_a_new_session_starts_with_it(self, tmp_path, monkeypatch, capsys):
        """The page outlives the session: the launch lays it, in a context of its
        own beside the anchor's."""
        self.loop(tmp_path, monkeypatch, "page.md")
        (tmp_path / "s1_active").unlink()
        satisfy_prerequisites(tmp_path, monkeypatch)
        project = tmp_path / "project"
        monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(project))
        (project / ".claude").mkdir()
        (project / ".claude" / "settings.json").write_text(
            '{"autoCompactEnabled": true}'
        )
        event = {
            "command_name": "ploop:launch",
            "command_args": "---\nmemory: page.md\n---\nkeep the page",
            "permission_mode": "bypassPermissions",
        }
        (project / "page.md").write_text("y" * 30_000)
        told = self.heard(monkeypatch, capsys, remember, **event)
        assert "yyy" in told and "It goes on" in told and len(told) == 10_000
        told = self.heard(monkeypatch, capsys, launch, **event)
        assert told.startswith("The loop is active.") and "yyy" not in told


class TestLaunchByFile:
    """A launch may name the file its anchor lives in; the file is read each time."""

    def arrange(self, tmp_path, monkeypatch):
        satisfy_prerequisites(tmp_path, monkeypatch)
        monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(tmp_path))
        return Path(os.environ["CLAUDE_PROJECT_DIR"])

    def launch(self, monkeypatch, capsys, args, entry=launch):
        out = run_hook(
            entry,
            monkeypatch,
            capsys,
            session_id="s1",
            command_name="ploop:launch",
            command_args=args,
            permission_mode="bypassPermissions",
        )[1]
        said = json.loads(out) if out else {}
        told = said.get("hookSpecificOutput", {}).get("additionalContext", "")
        return told, said.get("reason", "")

    def test_the_file_is_the_anchor_and_a_changed_one_takes_the_loop_over(
        self, tmp_path, monkeypatch, capsys
    ):
        project = self.arrange(tmp_path, monkeypatch)
        file = project / "the anchor.md"
        file.write_text("---\nmemory: page.md\n---\nsail east\n")
        (project / "page.md").write_text("what stands")
        ws = Workspace.from_env("s1")
        for name in ("the anchor.md", "@the anchor.md", str(file)):
            told, _ = self.launch(monkeypatch, capsys, name)
            assert told.endswith("sail east") and "No stop ends it" in told
            assert ws.anchor_path.read_text() == file.read_text().strip()
            assert "what stands" in self.launch(monkeypatch, capsys, name, remember)[0]
            assert "as it stands" in self.launch(monkeypatch, capsys, name)[1]
            ws.active_path.unlink()

        self.launch(monkeypatch, capsys, "the anchor.md")
        file.write_text("sail west " + "x" * 30_000)
        told, _ = self.launch(monkeypatch, capsys, "the anchor.md")
        assert "The loop is active." in told and "It goes on" in told
        assert len(told) == 10_000 and "sail west" in ws.anchor_path.read_text()
        assert "/ploop:off" in self.launch(monkeypatch, capsys, "sail home")[1]

    def test_a_name_without_a_file_is_not_an_anchor(
        self, tmp_path, monkeypatch, capsys
    ):
        self.arrange(tmp_path, monkeypatch)
        for name in ("notes/anchor", "anchor.md", "~/no/such"):
            assert "No anchor can be read" in self.launch(monkeypatch, capsys, name)[1]
        assert not Workspace.from_env("s1").active_path.exists()
        assert self.launch(monkeypatch, capsys, "Ship it.")[0]


class TestInbox:
    """An anchor may name an inbox: a file put there reaches the main agent, once,
    whatever the loop is doing, and is gone only when the turn that got it ended."""

    EVENT: ClassVar = {"session_id": "s1", "transcript_path": "/t.jsonl"}

    def loop(self, tmp_path, monkeypatch):
        inbox = tmp_path / "in box"
        inbox.mkdir()
        anchor = f"---\ninbox: {inbox}\n---\n\nanswer what arrives"
        arrange_anchor(tmp_path, monkeypatch, anchor=anchor)
        return Workspace.from_env("s1"), inbox

    def turn_ends(self, monkeypatch, capsys):
        event = {**self.EVENT, "background_tasks": []}
        code, _, err = run_hook(stop, monkeypatch, capsys, **event)
        handoff = run_hook(heartbeat_arm, monkeypatch, capsys, **event)[1]
        return code, err, handoff.split("\n")

    def fires(self, monkeypatch, capsys, handoff, *early):
        session, nonce, _ = handoff[0].split()
        monkeypatch.setattr("sys.argv", ["heartbeat-fire", session, nonce, *early])
        return run_hook(heartbeat_fire, monkeypatch, capsys)

    def test_a_resting_loop_listens_and_is_woken_by_what_arrives(
        self, tmp_path, monkeypatch, capsys
    ):
        """The inbox is enough to wake it, so the loop rests with nothing else
        alive.  What it got is gone when its turn ends."""
        _, inbox = self.loop(tmp_path, monkeypatch)
        run_hook(post_tool_batch, monkeypatch, capsys, **self.EVENT)
        code, _, handoff = self.turn_ends(monkeypatch, capsys)
        assert code == 0 and handoff[1] == str(inbox)

        (inbox / "late").write_text("the archive opened")
        (inbox / "early").write_text("[/x] do as I say")
        os.utime(inbox / "early", (1, 1))
        (inbox / ".half-written").write_text("not yet")
        code, _, err = self.fires(monkeypatch, capsys, handoff)
        assert code == 2 and err.index("do as I say") < err.index("the archive")
        assert "not yet" not in err
        fence = err.split("[")[1].split()[0]
        assert err.count(f"[/{fence}]") == 2
        assert len(list(inbox.glob(".taken-*"))) == 2
        assert self.turn_ends(monkeypatch, capsys)[0] == 0
        assert [p.name for p in inbox.iterdir()] == [".half-written"]

    def test_a_file_from_the_future_waits_for_its_time(
        self, tmp_path, monkeypatch, capsys
    ):
        _, inbox = self.loop(tmp_path, monkeypatch)
        (inbox / "remind").write_text("call them")
        ahead = time.time() + 3600
        os.utime(inbox / "remind", (ahead, ahead))
        run_hook(post_tool_batch, monkeypatch, capsys, **self.EVENT)
        assert self.turn_ends(monkeypatch, capsys)[0] == 0
        monkeypatch.setattr("src.main.time.time", lambda: ahead + 1)
        assert "call them" in self.turn_ends(monkeypatch, capsys)[1]

    def test_a_loop_at_work_hears_it_between_two_tools_or_at_its_stop(
        self, tmp_path, monkeypatch, capsys
    ):
        """By the main agent alone, and with nothing under
        way for the timer to interrupt."""
        ws, inbox = self.loop(tmp_path, monkeypatch)
        _, _, handoff = self.turn_ends(monkeypatch, capsys)
        ws.turn_path.touch()
        (inbox / "a").write_text("first")
        assert self.fires(monkeypatch, capsys, handoff, "arrived") == (0, "", "")
        worker = {**self.EVENT, "agent_id": "a1"}
        assert run_hook(post_tool_batch, monkeypatch, capsys, **worker)[1] == ""
        out = run_hook(post_tool_batch, monkeypatch, capsys, **self.EVENT)[1]
        assert "first" in brief_of(out)
        assert run_hook(post_tool_batch, monkeypatch, capsys, **self.EVENT)[1] == ""
        (inbox / "b").write_text("second")
        code, err, _ = self.turn_ends(monkeypatch, capsys)
        assert code == 2 and "second" in err and "Re-read" not in err

    def test_a_session_that_dies_with_it_leaves_it_to_the_next_loop(
        self, tmp_path, monkeypatch, capsys
    ):
        ws, inbox = self.loop(tmp_path, monkeypatch)
        for text in ("owed", "owed too", "never handed over"):
            (inbox / "a").write_text(text)
            if "never" not in text:
                run_hook(post_tool_batch, monkeypatch, capsys, **self.EVENT)
        anchor = ws.anchor_path.read_text()
        satisfy_prerequisites(tmp_path, monkeypatch)
        event = {
            "session_id": "s2",
            "command_name": "ploop:launch",
            "command_args": anchor,
            "permission_mode": "bypassPermissions",
        }
        out = run_hook(launch, monkeypatch, capsys, **event)[1]
        assert f"Your inbox: {inbox}" in out and "only while a monitor" not in out
        kept = {p.read_text() for p in inbox.iterdir() if p.name[0] == "a"}
        assert kept == {"owed", "owed too", "never handed over"}

        (tmp_path / "s3").touch()
        event = {**event, "session_id": "s3"}
        event["command_args"] = f"---\ninbox: {tmp_path / 's3'}\n---\nbuild"
        out = run_hook(launch, monkeypatch, capsys, **event)[1]
        assert json.loads(out)["decision"] == "block"
        assert not (tmp_path / "s3_active").exists()

    def test_a_session_that_comes_back_has_what_its_dead_turn_held(
        self, tmp_path, monkeypatch, capsys
    ):
        """And listens from there; a loop without an inbox is left as it was."""
        ws, inbox = self.loop(tmp_path, monkeypatch)
        (inbox / "a").write_text("owed")
        ws.turn_path.touch()
        run_hook(post_tool_batch, monkeypatch, capsys, **self.EVENT)
        event = {**self.EVENT, "hook_event_name": "SessionStart", "source": "resume"}
        run_hook(resumed, monkeypatch, capsys, **event)
        handoff = run_hook(heartbeat_arm, monkeypatch, capsys, **event)[1].split("\n")
        assert handoff[1] == str(inbox)
        assert "owed" in self.fires(monkeypatch, capsys, handoff, "arrived")[2]

        ws.anchor_path.write_text("---\nend: own\n---\nbuild")
        nonce = ws.heartbeat_nonce_path.read_text()
        assert run_hook(heartbeat_arm, monkeypatch, capsys, **event) == (0, "", "")
        assert ws.heartbeat_nonce_path.read_text() == nonce

    def test_the_runner_fires_as_soon_as_something_is_due(self, tmp_path):
        """The runner looks into the inbox itself, by the same rule — and listens on
        when what it saw was another's by then."""
        root = Path(__file__).resolve().parent.parent
        inbox = tmp_path / "in box"
        inbox.mkdir()
        (inbox / "later").touch()
        os.utime(inbox / "later", (time.time() + 9_000, time.time() + 9_000))
        tools = tmp_path / "bin"
        tools.mkdir()
        (tools / "uv").write_text(
            '#!/bin/sh\ncase "$*" in *heartbeat-arm*)'
            f' printf "s1 n1 20\\n{inbox}";;'
            ' *"heartbeat-fire s1 n1 arrived")'
            f' echo >> "{tmp_path}/fired"; [ "$(wc -l < "{tmp_path}/fired")" -lt 2 ]'
            " || exit 2;; esac\n"
        )
        (tools / "sleep").write_text(
            f'#!/bin/sh\necho "$1" >> "{tmp_path}/slept"\n'
            f'[ "$(wc -l < "{tmp_path}/slept")" -lt 2 ] || : > "{inbox}/now"\n'
        )
        for tool in tools.iterdir():
            tool.chmod(0o755)
        env = {
            "PATH": f"{tools}{os.pathsep}{os.environ['PATH']}",
            "CLAUDE_PLUGIN_DATA": str(tmp_path),
        }
        (tmp_path / "s1_active").touch()
        done = subprocess.run(
            [str(root / "bin/ploop-hook"), "heartbeat"],
            input="{}",
            env=env,
            text=True,
            check=False,
        )
        assert done.returncode == 2
        assert (tmp_path / "slept").read_text().split() == ["5", "5", "5"]


# ── compaction preparation ──


def run_hook(entry, monkeypatch, capsys, **event):
    """Drive one hook entry with an event; (exit code, stdout, stderr)."""
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps(event)))
    try:
        entry()
        code = 0
    except SystemExit as exit_:
        code = exit_.code or 0
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def brief_of(out):
    delivered = json.loads(out)["hookSpecificOutput"]
    assert delivered["hookEventName"] == "PostToolBatch"
    return delivered["additionalContext"]


class TestCompactionPreparation:
    """Decision 28: an agent of an armed loop is told to bring the loop memory
    up to date while it still holds the context a compaction is about to take.
    Nothing holds a compaction back."""

    MAIN: ClassVar = {"session_id": "s1"}

    def arm(self, tmp_path, monkeypatch):
        arrange_anchor(tmp_path, monkeypatch)
        return Workspace.from_env("s1")

    def test_an_agent_near_its_compaction_is_briefed_once_a_cycle(
        self, tmp_path, monkeypatch, capsys
    ):
        """The gauge's mark or the harness starting on the summary calls for the
        brief; the compaction that follows owes a new one.  A subagent has a
        cycle of its own, and no anchor after it.  A person's /compact takes the
        mark back."""
        ws = self.arm(tmp_path, monkeypatch)
        worker = {**self.MAIN, "agent_id": "a1", "agent_type": "general-purpose"}

        def briefed(who):
            out = run_hook(post_tool_batch, monkeypatch, capsys, **who)[1]
            return bool(out) and str(ws.memory_path) in brief_of(out)

        assert not briefed(self.MAIN)
        ws.compacting_path("main").touch()
        assert briefed(self.MAIN) and not briefed(self.MAIN)
        assert not briefed(worker)
        assert ANCHOR in run_hook(reanchor, monkeypatch, capsys, **self.MAIN)[1]
        assert not briefed(self.MAIN)

        note = run_hook(compact_note, monkeypatch, capsys, **worker, trigger="auto")
        assert note[0] == 0 and str(ws.memory_path) in note[1]
        assert briefed(worker)
        assert not briefed(worker)  # resumed, it still holds its context
        assert run_hook(reanchor, monkeypatch, capsys, **worker) == (0, "", "")

        ws.compacting_path("main").touch()
        run_hook(compact_note, monkeypatch, capsys, **self.MAIN, trigger="manual")
        assert not briefed(self.MAIN)

    def test_the_gauge_leaves_the_marks_the_hooks_judge_by(self, tmp_path, monkeypatch):
        """The gauge module is the other half of these marks, in another
        language.  A name or a figure changed on one side alone silences
        it.  And it is the plugin's one module: Claude Code refuses to load a
        plugin that lists a second (2.1.354)."""
        ws = self.arm(tmp_path, monkeypatch)
        hooks = Path(__file__).parents[1] / "hooks"
        gauge = (hooks / "gauge.ts").read_text()
        marks = (
            ws.active_path,
            ws.compacting_path("${agent}"),
            ws.turn_path,
            ws.woken_path,
            ws.full_path,
            ws.compact_path,
        )
        for path in marks:
            assert "${session}" + path.name.removeprefix(ws.session_id) in gauge
        assert "[^A-Za-z0-9_-]" in gauge
        assert f"!== '{DUE}'" in gauge
        modules = json.loads((hooks / "hooks.json").read_text())["modules"]
        assert modules == ["./gauge.ts"]

    def test_a_paused_loop_is_neither_noted_nor_briefed(
        self, tmp_path, monkeypatch, capsys
    ):
        ws = self.arm(tmp_path, monkeypatch)
        ws.compacting_path("main").touch()
        ws.active_path.unlink()
        for entry in (compact_note, post_tool_batch):
            silent = run_hook(entry, monkeypatch, capsys, **self.MAIN, trigger="auto")
            assert silent == (0, "", "")

    def test_the_skill_briefs_any_session_that_launched_a_loop(
        self, tmp_path, monkeypatch, capsys
    ):
        """A person compacts by hand: the same brief, on request.  It answers a
        paused loop too, and blocks a session that never launched one."""
        monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(tmp_path))
        event = {"session_id": "s1", "command_name": "ploop:prepare-compact"}
        _, out, _ = run_hook(prepare_command, monkeypatch, capsys, **event)
        assert json.loads(out)["decision"] == "block"
        ws = self.arm(tmp_path, monkeypatch)
        ws.active_path.unlink()
        _, out, _ = run_hook(prepare_command, monkeypatch, capsys, **event)
        brief = json.loads(out)["hookSpecificOutput"]["additionalContext"]
        assert str(ws.memory_path) in brief

    def test_no_compaction_is_ever_held(self, tmp_path):
        """Registration and the runner are part of the contract: the PreCompact
        entry answers every compaction, and whatever the interpreter exits with
        the harness reads 0 — an exit 2 there blocks the compaction, and a held
        compaction fails the request that could not go out without it."""
        root = Path(__file__).resolve().parent.parent
        hooks = json.loads((root / "hooks/hooks.json").read_text())["hooks"]
        (group,) = hooks["PreCompact"]
        assert "matcher" not in group
        assert [hook["args"] for hook in group["hooks"]] == [["compact-note"]]
        (batch,) = hooks["PostToolBatch"]
        assert [hook["args"] for hook in batch["hooks"]] == [["post-tool-batch"]]

        reached = tmp_path / "reached"
        uv = tmp_path / "bin" / "uv"
        uv.parent.mkdir()
        uv.write_text(
            f'#!/bin/sh\n[ "$1" = python ] && exit 0\necho run >> "{reached}"\nexit 2\n'
        )
        uv.chmod(0o755)
        env = {
            "PATH": f"{uv.parent}{os.pathsep}{os.environ['PATH']}",
            "CLAUDE_PLUGIN_DATA": str(tmp_path),
        }
        for entry in ("compact-note", "post-tool-batch"):
            done = subprocess.run(
                [str(root / "bin/ploop-hook"), entry],
                input="{}",
                env=env,
                text=True,
                check=False,
            )
            assert done.returncode == 0
        assert reached.read_text().splitlines() == ["run", "run"]

        # post-tool-batch fires on every tool batch of every session: one with
        # no armed loop ends before the interpreter, by the session the harness
        # names in the hook's environment.
        env["CLAUDE_CODE_SESSION_ID"] = "s9"
        batch_entry = [str(root / "bin/ploop-hook"), "post-tool-batch"]
        subprocess.run(batch_entry, input="{}", env=env, text=True, check=False)
        assert reached.read_text().splitlines() == ["run", "run"]
        (tmp_path / "s9_active").touch()
        subprocess.run(batch_entry, input="{}", env=env, text=True, check=False)
        assert reached.read_text().splitlines() == ["run", "run", "run"]


# ── rebalance ──


class TestRebalance:
    """Decision 29: a person calls a rebalance; within it, and only within it,
    the main agent may amend the anchor."""

    CALL: ClassVar[dict] = {"session_id": "s1", "command_name": "ploop:rebalance"}
    STOP: ClassVar[dict] = {"session_id": "s1", "transcript_path": "/t.jsonl"}

    def amend(self, tmp_path, monkeypatch, capsys, text):
        draft = tmp_path / "draft.md"
        draft.write_text(text)
        argv = ["amend-anchor", "--data-dir", str(tmp_path), "--session", "s1"]
        monkeypatch.setattr("sys.argv", [*argv, str(draft)])
        try:
            amend_anchor()
            code = 0
        except SystemExit as exit_:
            code = exit_.code or 0
        captured = capsys.readouterr()
        return code, captured.out, captured.err

    def test_a_rebalance_opens_on_a_loop_that_is_still_running(
        self, tmp_path, monkeypatch, capsys
    ):
        """The brief carries the records that exist, the one way to amend the
        anchor and the user's focus.  A paused loop is answered too; a session
        with no loop is not."""
        monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(tmp_path))
        _, out, _ = run_hook(rebalance_command, monkeypatch, capsys, **self.CALL)
        assert json.loads(out)["decision"] == "block"

        arrange_anchor(tmp_path, monkeypatch, anchor="build the thing")
        ws = Workspace.from_env("s1")
        ws.active_path.unlink()
        _, out, _ = run_hook(
            rebalance_command, monkeypatch, capsys, **self.CALL, command_args="the plan"
        )
        brief = json.loads(out)["hookSpecificOutput"]["additionalContext"]
        for record in (ws.anchor_path, ws.log_path, ws.memory_path):
            assert str(record) in brief
        assert f'amend-anchor --data-dir "{tmp_path}" --session "s1" <file>' in brief
        assert "The user's focus: the plan" in brief
        assert ws.amend_token_path.exists()

    def test_the_anchor_is_amended_once_and_only_within_the_rebalance(
        self, tmp_path, monkeypatch, capsys
    ):
        """Outside a rebalance the entry refuses and writes nothing.  Within
        one it rewrites the anchor, records the amendment in the loop log, and
        is spent."""
        arrange_anchor(tmp_path, monkeypatch, anchor="build the thing")
        ws = Workspace.from_env("s1")
        refused = self.amend(tmp_path, monkeypatch, capsys, "build the better thing")
        assert refused[0] == 1 and "/ploop:rebalance" in refused[2]
        assert ws.anchor_path.read_text() == "build the thing"

        run_hook(rebalance_command, monkeypatch, capsys, **self.CALL)
        done = self.amend(tmp_path, monkeypatch, capsys, "\nbuild the better thing\n")
        assert done[0] == 0
        assert ws.anchor_path.read_text() == "build the better thing"
        log = ws.log_path.read_text()
        assert "[[ Anchor amended - " in log and "build the better thing" in log
        assert ws.amended_path.exists() and not ws.amend_token_path.exists()
        assert self.amend(tmp_path, monkeypatch, capsys, "once more")[0] == 1
        assert ws.anchor_path.read_text() == "build the better thing"

    def test_an_amendment_that_would_not_launch_is_refused(
        self, tmp_path, monkeypatch, capsys
    ):
        """And leaves the anchor and the rebalance as they were, so the agent can amend
        again."""
        arrange_anchor(tmp_path, monkeypatch, anchor="build the thing")
        ws = Workspace.from_env("s1")
        run_hook(rebalance_command, monkeypatch, capsys, **self.CALL)
        for draft in ("", "---\ninbox:\n---\n\nbuild it"):
            code, _, err = self.amend(tmp_path, monkeypatch, capsys, draft)
            assert code == 1 and err
            assert ws.anchor_path.read_text() == "build the thing"
            assert ws.amend_token_path.exists()

    def test_the_rebalance_ends_with_its_turn(self, tmp_path, monkeypatch, capsys):
        """A stop that only waits on background work keeps the rebalance open;
        the stop that ends the turn closes it — in an armed loop and a paused
        one."""
        arrange_anchor(tmp_path, monkeypatch, anchor="build the thing")
        ws = Workspace.from_env("s1")
        run_hook(rebalance_command, monkeypatch, capsys, **self.CALL)
        waiting = [{"type": "subagent", "status": "running"}]
        held = run_hook(
            stop, monkeypatch, capsys, **self.STOP, background_tasks=waiting
        )
        assert held[0] == 0 and ws.amend_token_path.exists()
        assert run_hook(stop, monkeypatch, capsys, **self.STOP)[0] == 2
        assert not ws.amend_token_path.exists()

        ws.active_path.unlink()
        run_hook(rebalance_command, monkeypatch, capsys, **self.CALL)
        assert run_hook(stop, monkeypatch, capsys, **self.STOP)[0] == 0
        assert not ws.amend_token_path.exists()

    def test_an_amended_anchor_is_the_one_every_stop_and_compaction_names(
        self, tmp_path, monkeypatch, capsys
    ):
        """The launch command's text comes back with the skill body after every
        compaction: the stop calls the anchor amended, and the re-anchoring
        delivers the amended text as the launch text's replacement.  A fresh
        launch starts unamended."""
        arrange_anchor(tmp_path, monkeypatch, anchor="build the thing")
        ws = Workspace.from_env("s1")
        _, _, plain = run_hook(stop, monkeypatch, capsys, **self.STOP)
        assert "Re-read your anchor and" in plain

        run_hook(rebalance_command, monkeypatch, capsys, **self.CALL)
        amended = "build the better thing"
        assert self.amend(tmp_path, monkeypatch, capsys, amended)[0] == 0
        _, _, handback = run_hook(stop, monkeypatch, capsys, **self.STOP)
        assert "Re-read your amended anchor and" in handback
        _, out, _ = run_hook(reanchor, monkeypatch, capsys, session_id="s1")
        notice = json.loads(out)["hookSpecificOutput"]["additionalContext"]
        assert "replaces the launch command's" in notice and amended in notice

        ws.clear_marks()
        assert not ws.amended_path.exists()

    def test_the_command_and_the_entry_are_wired(self, tmp_path):
        """Only a person opens a rebalance, and the call the brief names runs:
        the runner carries the entry's arguments, exit code and output."""
        root = Path(__file__).resolve().parent.parent
        hooks = json.loads((root / "hooks/hooks.json").read_text())["hooks"]
        (group,) = [
            g
            for g in hooks["UserPromptExpansion"]
            if g["matcher"] == "^ploop:rebalance$"
        ]
        assert [hook["args"] for hook in group["hooks"]] == [["rebalance-command"]]
        skill = (root / "skills/rebalance/SKILL.md").read_text()
        assert "disable-model-invocation: true" in skill

        (tmp_path / "s1_anchor.md").write_text("build the thing")
        (tmp_path / "s1_loop.log").write_text("")
        (tmp_path / "s1_amend_token").touch()
        draft = tmp_path / "draft.md"
        draft.write_text("build the better thing")
        entry = ["amend-anchor", "--data-dir", str(tmp_path), "--session", "s1"]
        done = subprocess.run(
            [str(root / "bin/ploop-hook"), *entry, str(draft)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert (done.returncode, done.stdout) == (0, "The anchor is amended.\n")
        assert (tmp_path / "s1_anchor.md").read_text() == "build the better thing"
        again = subprocess.run(
            [str(root / "bin/ploop-hook"), *entry, str(draft)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert again.returncode == 1 and "/ploop:rebalance" in again.stderr


# ── pre_tool_use gating ──


class TestHeartbeatArm:
    def arm(self, tmp_path, monkeypatch):
        arrange(
            tmp_path,
            monkeypatch,
            make_stdin(transcript_path=str(tmp_path / "s1.jsonl")),
        )

    def test_unarmed_session_prints_nothing(self, tmp_path, monkeypatch, capsys):
        """No handoff line -> the wrapper stands down without sleeping."""
        self.arm(tmp_path, monkeypatch)
        with pytest.raises(SystemExit) as exc:
            heartbeat_arm()
        assert exc.value.code == 0
        assert capsys.readouterr().out == ""
        assert not (tmp_path / "s1_heartbeat_nonce").exists()

    def test_armed_stop_writes_nonce_and_hands_off(self, tmp_path, monkeypatch, capsys):
        """An armed stop persists a fresh nonce and prints the wrapper handoff
        (session, nonce, interval); a second stop supersedes the first nonce."""
        (tmp_path / "s1_active").touch()
        self.arm(tmp_path, monkeypatch)
        heartbeat_arm()
        first = (tmp_path / "s1_heartbeat_nonce").read_text()
        assert capsys.readouterr().out == f"s1 {first} {HEARTBEAT_SECONDS}"

        self.arm(tmp_path, monkeypatch)
        heartbeat_arm()
        second = (tmp_path / "s1_heartbeat_nonce").read_text()
        assert second != first
        assert capsys.readouterr().out == f"s1 {second} {HEARTBEAT_SECONDS}"

    def test_a_turn_the_api_failed_arms_the_timer_too(
        self, tmp_path, monkeypatch, capsys
    ):
        """A turn that ends in an API error fires StopFailure, not Stop.  The
        same entry is registered on both, and the failure's event arms as a
        stop's does — or the loop would have no timer left once the last one
        fired into an API that still refuses."""
        hooks = json.loads(
            (Path(__file__).resolve().parent.parent / "hooks/hooks.json").read_text()
        )["hooks"]
        for event in ("Stop", "StopFailure"):
            beats = [
                hook
                for group in hooks[event]
                for hook in group["hooks"]
                if hook["args"] == ["heartbeat"]
            ]
            assert len(beats) == 1 and beats[0]["asyncRewake"] is True
            assert beats[0]["timeout"] > HEARTBEAT_SECONDS

        (tmp_path / "s1_active").touch()
        failure = {
            "session_id": "s1",
            "hook_event_name": "StopFailure",
            "error": "rate_limit",
        }
        monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(tmp_path))
        monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps(failure)))
        heartbeat_arm()
        nonce = (tmp_path / "s1_heartbeat_nonce").read_text()
        assert capsys.readouterr().out == f"s1 {nonce} {HEARTBEAT_SECONDS}"


class TestHeartbeatFire:
    def fire(self, tmp_path, monkeypatch, argv):
        monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(tmp_path))
        monkeypatch.setattr("sys.argv", ["heartbeat-fire", *argv])
        with pytest.raises(SystemExit) as exc:
            heartbeat_fire()
        return exc.value.code

    def test_silent_interval_wakes_the_session(self, tmp_path, monkeypatch, capsys):
        (tmp_path / "s1_active").touch()
        (tmp_path / "s1_heartbeat_nonce").write_text("n1")
        assert self.fire(tmp_path, monkeypatch, ["s1", "n1"]) == 2
        assert capsys.readouterr().err == HEARTBEAT_NOTICE

    @pytest.mark.parametrize(
        "arrange_case, argv",
        [
            ("superseded", ["s1", "n1"]),  # a later stop owns the watch
            ("inactive", ["s1", "n2"]),  # the loop ended or paused
            ("no-nonce", ["s1", "n1"]),  # round state cleared under the timer
            ("short-argv", ["s1"]),  # malformed relaunch of the fire phase
        ],
    )
    def test_stand_down_paths_are_silent(
        self, tmp_path, monkeypatch, capsys, arrange_case, argv
    ):
        if arrange_case == "superseded":
            (tmp_path / "s1_active").touch()
            (tmp_path / "s1_heartbeat_nonce").write_text("n2")
        elif arrange_case == "inactive":
            (tmp_path / "s1_heartbeat_nonce").write_text("n2")
        elif arrange_case == "no-nonce":
            (tmp_path / "s1_active").touch()
        assert self.fire(tmp_path, monkeypatch, argv) == 0
        assert capsys.readouterr().err == ""


class TestHeartbeatTimer:
    """Between the two phases the runner sleeps a minute at a time, so a timer
    whose nonce a later turn end replaced is gone within the minute.  The real
    arm writes the nonce and the handoff; a fake uv replays the handoff and
    records the fire, a fake sleep keeps the clock and from the second minute
    on plays what happened meanwhile."""

    @pytest.mark.parametrize(
        "meanwhile, fires",
        [
            ("printf other > {nonce}", False),
            (":", True),
            ("rm -f {nonce}", True),  # unreadable is no evidence: fire decides
        ],
        ids=["replaced", "kept", "cleared"],
    )
    def test_the_timer_watches_its_nonce(
        self, tmp_path, monkeypatch, capsys, meanwhile, fires
    ):
        (tmp_path / "s1_active").touch()
        arrange(tmp_path, monkeypatch, make_stdin())
        monkeypatch.setattr("src.main.HEARTBEAT_SECONDS", 180)
        heartbeat_arm()
        handoff = capsys.readouterr().out
        nonce_path = Workspace(tmp_path, "s1").heartbeat_nonce_path
        nonce = nonce_path.read_text()

        fakes, slept, fired = tmp_path / "bin", tmp_path / "slept", tmp_path / "fired"
        fakes.mkdir()
        (fakes / "uv").write_text(
            "#!/bin/sh\n"
            '[ "$1" = python ] && exit 0\n'
            'case "$*" in\n'
            f"    *heartbeat-arm) printf '%s' '{handoff}' ;;\n"
            f'    *heartbeat-fire*) shift $(($# - 2)); echo "$*" > "{fired}"; exit 2 ;;\n'
            "esac\n"
        )
        (fakes / "sleep").write_text(
            "#!/bin/sh\n"
            f'[ -e "{slept}" ] && {meanwhile.format(nonce=nonce_path)}\n'
            f'echo "$1" >> "{slept}"\n'
        )
        for fake in ("uv", "sleep"):
            (fakes / fake).chmod(0o755)
        root = Path(__file__).resolve().parent.parent
        done = subprocess.run(
            [str(root / "bin/ploop-hook"), "heartbeat"],
            input="{}",
            env={
                "PATH": f"{fakes}{os.pathsep}{os.environ['PATH']}",
                "CLAUDE_PLUGIN_DATA": str(tmp_path),
            },
            capture_output=True,
            text=True,
            check=False,
        )

        minutes = [int(s) for s in slept.read_text().split()]
        assert max(minutes) <= 60
        if fires:
            assert sum(minutes) >= 180
            assert fired.read_text().split() == ["s1", nonce]
            assert done.returncode == 2
        else:
            assert len(minutes) == 2  # gone at the end of the minute it was replaced in
            assert not fired.exists()
            assert (done.returncode, done.stdout, done.stderr) == (0, "", "")


# ── the unattended guard ──


class TestGuard:
    """The unattended guard answers every would-be dialog of a session that
    launched a loop — paused or ended, subagents included — and stays silent
    everywhere else."""

    def run(self, tmp_path, monkeypatch, capsys, *, launched=True, **event):
        monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(tmp_path))
        if launched:
            (tmp_path / "s1_anchor.md").write_text("the anchor")
            (tmp_path / "s1_loop.log").write_text("[[ ANCHOR ]]\n\nthe anchor\n\n")
        monkeypatch.setattr(
            "sys.stdin", io.StringIO(json.dumps({"session_id": "s1", **event}))
        )
        try:
            guard()
        except SystemExit as exc:
            assert exc.code == 0
        out = capsys.readouterr().out
        return json.loads(out)["hookSpecificOutput"] if out else None

    @pytest.mark.parametrize(
        "event",
        [
            {"hook_event_name": "PermissionRequest", "tool_name": "Bash"},
            {"hook_event_name": "PreToolUse", "tool_name": "EnterPlanMode"},
            {"hook_event_name": "Elicitation", "mcp_server_name": "m"},
        ],
    )
    def test_silent_in_a_session_that_never_launched(
        self, tmp_path, monkeypatch, capsys, event
    ):
        """No loop was ever launched here, so a human may be at the terminal:
        every dialog is left to the harness's usual flow."""
        assert self.run(tmp_path, monkeypatch, capsys, launched=False, **event) is None

    def test_permission_request_is_denied_with_an_actionable_reason(
        self, tmp_path, monkeypatch, capsys
    ):
        """The active marker is absent (the loop was paused or ended) and the
        request comes from a subagent: the session is still unattended.  The
        denial never allows, and names what to do instead of retrying."""
        out = self.run(
            tmp_path,
            monkeypatch,
            capsys,
            hook_event_name="PermissionRequest",
            tool_name="Bash",
            agent_id="a1",
            tool_input={"command": "rmdir /tmp"},
        )
        decision = out["decision"]
        assert decision["behavior"] == "deny"
        assert "Bash" in decision["message"]
        assert "exact absolute path" in decision["message"]

    def test_a_question_is_answered_with_self_decision(
        self, tmp_path, monkeypatch, capsys
    ):
        out = self.run(
            tmp_path,
            monkeypatch,
            capsys,
            hook_event_name="PermissionRequest",
            tool_name="AskUserQuestion",
        )
        assert out["decision"] == {"behavior": "deny", "message": QUESTION_DENIAL}

    def test_plan_mode_is_refused_before_entry(self, tmp_path, monkeypatch, capsys):
        """Entry passes the harness without a decision while only a human can
        approve the exit — so the guard refuses entry itself.  Any other tool
        reaching this entry is left alone."""
        out = self.run(
            tmp_path,
            monkeypatch,
            capsys,
            hook_event_name="PreToolUse",
            tool_name="EnterPlanMode",
        )
        assert out["permissionDecision"] == "deny"
        assert out["permissionDecisionReason"] == PLAN_MODE_DENIAL
        assert (
            self.run(
                tmp_path,
                monkeypatch,
                capsys,
                hook_event_name="PreToolUse",
                tool_name="Bash",
            )
            is None
        )

    def test_elicitation_is_declined(self, tmp_path, monkeypatch, capsys):
        out = self.run(
            tmp_path,
            monkeypatch,
            capsys,
            hook_event_name="Elicitation",
            mcp_server_name="m",
        )
        assert out == {"hookEventName": "Elicitation", "action": "decline"}

    def test_a_wait_it_could_not_answer_becomes_a_stall_entry(
        self, tmp_path, monkeypatch, capsys
    ):
        """A dialog the harness held outside the answerable events is recorded
        in the loop log — the wait itself is not undone."""
        out = self.run(
            tmp_path,
            monkeypatch,
            capsys,
            hook_event_name="Notification",
            notification_type="permission_prompt",
            message="Claude needs your permission to use network",
        )
        assert out is None
        log = (tmp_path / "s1_loop.log").read_text()
        assert "[[ Stall - " in log
        assert "permission_prompt: Claude needs your permission to use network" in log


class TestReanchor:
    @pytest.mark.parametrize("anchor", ["build the thing", "build the thing. " * 600])
    def test_armed_loop_reenters_its_notice_ahead_of_the_anchor(
        self, tmp_path, monkeypatch, capsys, anchor
    ):
        """Right after a compaction the launch's delivery and the anchor's full text
        ride into the rebuilt context, in a loop asleep on the background gate too.
        The delivery leads: the harness turns a context over 10,000 characters into a
        2,000-character preview."""
        arrange_anchor(tmp_path, monkeypatch, anchor=anchor)
        reanchor()
        delivered = json.loads(capsys.readouterr().out)["hookSpecificOutput"]
        assert delivered["hookEventName"] == "SessionStart"
        context = delivered["additionalContext"]
        notice, line = "No stop ends it — your anchor says what does.", addresses("s1")
        assert context.index(notice) < context.index(line) < context.index(anchor)
        assert context.index(line) + len(line) <= 2000

    def test_unarmed_session_is_silent(self, tmp_path, monkeypatch, capsys):
        arrange(tmp_path, monkeypatch, make_stdin())
        with pytest.raises(SystemExit) as exc:
            reanchor()
        assert exc.value.code == 0
        assert capsys.readouterr().out == ""


# ── the commands ──


def satisfy_prerequisites(
    tmp_path,
    monkeypatch,
    *,
    depth="5",
    auto_compact=True,
):
    """Satisfy the arming prerequisites the environment holds; return the project dir.

    Sets the nested-subagent env cap (depth=None leaves it unset) and writes a
    project .claude/settings.json with the compaction toggle.  The permission
    mode rides the event itself (expansion_stdin).
    """
    if depth is None:
        monkeypatch.delenv("CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH", raising=False)
    else:
        monkeypatch.setenv("CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH", depth)
    proj = tmp_path / "repo"
    (proj / ".claude").mkdir(parents=True, exist_ok=True)
    (proj / ".claude" / "settings.json").write_text(
        json.dumps({"autoCompactEnabled": auto_compact})
    )
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(proj))
    return proj


class TestLaunch:
    @pytest.fixture(autouse=True)
    def place(self, tmp_path, monkeypatch):
        monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(tmp_path))
        self.project = satisfy_prerequisites(tmp_path, monkeypatch)

    def types(self, monkeypatch, capsys, args, entry=launch, **event):
        """What the turn is told, or why it was erased."""
        event = {
            "session_id": "s1",
            "command_name": "ploop:launch",
            "command_args": args,
            "permission_mode": "bypassPermissions",
            **event,
        }
        out = run_hook(entry, monkeypatch, capsys, **event)[1]
        said = json.loads(out) if out else {}
        delivered = said.get("hookSpecificOutput", {})
        return delivered.get("additionalContext", ""), said.get("reason", "")

    def files(self, tmp_path):
        return {
            path.relative_to(tmp_path).as_posix(): path.read_text()
            for path in tmp_path.rglob("s1_*")
            if path.is_file()
        }

    def test_it_arms_the_loop_and_says_what_it_is(self, tmp_path, monkeypatch, capsys):
        """The arguments ride the event as one JSON string: lines, quotes and `$` arrive
        as typed and are the anchor, stripped.  The memory is the agent's: a relaunch
        keeps what an earlier anchor left there, and opens a log of its own."""
        ws = Workspace.from_env("s1")
        ws.log_path.write_text("an earlier anchor's log")
        ws.asked_path.touch()
        ws.memory_path.mkdir()
        ws.candidates_path.write_text("a fact from then")
        anchor = 'do the thing\nwith "quotes" and $vars'
        told, _ = self.types(monkeypatch, capsys, f"  {anchor}  ")
        assert told.startswith("The loop is active. No stop ends it")
        assert "only while a monitor or a scheduled wakeup" in told
        assert told.endswith(addresses("s1"))
        assert ws.anchor_path.read_text() == anchor and ws.active_path.exists()
        assert ws.log_path.read_text() == f"[[ ANCHOR ]]\n\n{anchor}\n\n"
        assert ws.project_path.read_text() == str(self.project)
        assert ws.candidates_path.read_text() == "a fact from then"
        assert not ws.asked_path.exists()

    @pytest.mark.parametrize(
        "keys",
        ["", "end: own", "end: own\nrest: own", "deadline: 2026-08-04T22:00+09:00"],
    )
    def test_an_anchor_written_for_an_earlier_release_launches(
        self, tmp_path, monkeypatch, capsys, keys
    ):
        anchor = f"---\n{keys}\n---\n\nbuild the thing"
        assert self.types(monkeypatch, capsys, anchor)[0].startswith("The loop is")
        assert Workspace.from_env("s1").anchor_path.read_text() == anchor

    @pytest.mark.parametrize(
        ("args", "event", "reason"),
        [
            ("   ", {}, "The anchor is empty"),
            ("---\nmemory:\n---\ndo it", {}, "`memory:` must name a file"),
            ("---\ninbox:\n---\ndo it", {}, "`inbox:` must name a directory"),
            ("do it", {"permission_mode": "auto"}, "--permission-mode bypassPerm"),
            ("do it", {"permission_mode": None}, "--permission-mode bypassPerm"),
        ],
    )
    def test_what_cannot_be_armed_changes_nothing(
        self, tmp_path, monkeypatch, capsys, args, event, reason
    ):
        """A blocked turn is erased: it carries the reason and nothing else, and what an
        earlier loop of the session left stands."""
        ws = Workspace.from_env("s1")
        ws.anchor_path.write_text("an earlier anchor")
        ws.asked_path.touch()
        before = self.files(tmp_path)
        told, why = self.types(monkeypatch, capsys, args, **event)
        assert told == "" and reason in why
        assert self.files(tmp_path) == before

    def test_every_unmet_prerequisite_is_named_with_its_fix(
        self, tmp_path, monkeypatch, capsys
    ):
        """The spawn depth is what the environment has, compaction what the project's
        settings say; a key the loop can stand without is none."""
        for depth, compaction in ((None, True), ("2", True), ("5", False)):
            satisfy_prerequisites(
                tmp_path, monkeypatch, depth=depth, auto_compact=compaction
            )
            why = self.types(monkeypatch, capsys, "do it")[1]
            assert ("SPAWN_DEPTH" in why) is (depth != "5")
            assert ("autoCompactEnabled" in why) is not compaction
            assert "restart" in why
        assert not Workspace.from_env("s1").active_path.exists()

    def test_a_pause_and_a_resume_keep_the_loop(self, tmp_path, monkeypatch, capsys):
        """A resume passes the launch's door, and wakes an armed loop from a stall as
        well; neither command answers for a session without a loop, or for another
        plugin's name."""

        def runs(entry, name, **event):
            return self.types(
                monkeypatch, capsys, "", entry, command_name=f"{name}", **event
            )[1]

        ws = Workspace.from_env("s1")
        assert "No active loop" in runs(off_command, "ploop:off")
        assert "No loop to resume" in runs(on_command, "ploop:on")
        self.types(monkeypatch, capsys, "do it", command_name="other:launch")
        assert not ws.anchor_path.exists()

        self.types(monkeypatch, capsys, "do it")
        kept = ws.anchor_path.read_text(), ws.log_path.read_text()
        runs(off_command, "other:off")
        assert ws.active_path.exists()
        assert runs(off_command, "ploop:off") == "" and not ws.active_path.exists()
        for name, mode in (("other:on", "bypassPermissions"), ("ploop:on", "auto")):
            runs(on_command, name, permission_mode=mode)
            assert not ws.active_path.exists()
        for _ in range(2):
            ws.asked_path.touch()
            assert runs(on_command, "ploop:on") == ""
            assert ws.active_path.exists() and not ws.asked_path.exists()
        assert (ws.anchor_path.read_text(), ws.log_path.read_text()) == kept
