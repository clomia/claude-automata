"""ploop's hook entry points and the commands its main agent runs.

A hook can only answer its event, so the loop is driven by feedback: a stop is
blocked with what comes next. Why it is built this way is in ARCHITECTURE.md; the
numbers in this file are its decisions. A hook never breaks the session: what it
cannot read lets the action pass."""

import argparse
import json
import os
import re
import sys
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path

from src.prompt import (
    CONTEXT_CAP,
    cut_text,
    format_anchor_notice,
    format_arrivals,
    format_end_notice,
    format_hold,
    format_launch_notice,
    format_memory_text,
    format_prepare_notice,
    format_rebalance_brief,
    format_summary_note,
    frontmatter_fault,
    named_inbox,
    named_memory,
    utf16,
)
from src.state import CALLED, DUE, Workspace

# Decision 19.
HEARTBEAT_SECONDS = 10800

# The longest wait in whole minutes, as the runner sleeps, that ends inside a
# five-minute prompt cache (decision 30).
QUIET_SECONDS = 240
QUESTION_NONCE = "ask-"
# How long a loop at rest listens to its inbox before it is asked again; the hook's
# timeout in hooks.json is longer.
LISTEN_SECONDS = 7 * 24 * 3600

HEARTBEAT_NOTICE = (
    "Heartbeat: 3 hours without a stop — this session has likely been asleep. "
    "Audit everything alive in the background: kill what can never finish (a "
    "wait on a dead producer, an orphaned process); relaunch bounded (`timeout "
    "N`) if still needed. Then continue the anchor — and keep any further "
    "waiting in a background shell (a bounded `until` loop), so the loop "
    "sleeps on the gate instead of stopping empty-handed.\n"
)


# What a loop cannot stand without, and Claude Code's releases move (decision 18).
SPAWN_DEPTH_ENV = "CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH"
SPAWN_DEPTH_MIN = 5
PREREQUISITE_HEADER = (
    "ploop cannot arm until each of these holds — a settings change takes a "
    "Claude Code restart:"
)
NESTED_FIX = (
    '.claude/settings.json: "env": {"CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH": "5"}'
)
COMPACT_FIX = '.claude/settings.json: "autoCompactEnabled": true'
MODE_FIX = (
    "bypassPermissions mode: the loop runs unattended — start Claude Code with "
    "`claude --permission-mode bypassPermissions`, or Shift+Tab back to it if "
    "this session offers it (a repository's settings cannot grant this mode)"
)

# The unattended guard's answers — refine's guard gives the same, word for word
# (tests/test_unattended_contract.py).
QUESTION_DENIAL = (
    "Unattended run: nobody is here to answer. Decide yourself, state the "
    "assumption you made, and continue."
)
PLAN_MODE_DENIAL = (
    "Unattended run: leaving plan mode needs a human's approval, which never "
    "comes. Plan in your own reasoning and act."
)

NO_LOOP_TO_PREPARE = (
    "No loop was launched in this session — there is no loop memory to prepare."
)

RUNNER = Path(__file__).resolve().parent.parent / "bin" / "ploop-hook"
NO_LOOP_TO_REBALANCE = (
    "No loop in this session to rebalance. Launch one with /ploop:launch <anchor>."
)
NO_REBALANCE_OPEN = (
    "No rebalance is open: the anchor is amended only within a rebalance the user"
    " calls (/ploop:rebalance)."
)
NO_ARMED_LOOP = "Nothing was done: this session has no armed loop.\n"
COMPACTION_CALLED = (
    "The context is compacted as this turn ends. Another tool call takes this back.\n"
)


def permission_denial(tool: str) -> str:
    return (
        f"Unattended run: no human can approve this {tool} call, so it is "
        "denied. Do not retry it as written — rework the step so it needs no "
        "approval, or leave it undone, record why, and continue. A removal names "
        "its exact absolute path: never /, a top-level directory, ~, the working "
        "directory or its parents, or a variable followed by / or /*."
    )


def read_event() -> dict:
    try:
        return json.loads(sys.stdin.read())
    except json.JSONDecodeError, OSError:
        sys.exit(0)


def agent_key(event: dict) -> str:
    """The agent an event fired in, as part of a file name; the main one's events carry
    no id."""
    return re.sub(r"[^A-Za-z0-9_-]", "_", str(event.get("agent_id") or "")) or "main"


def claim(marker: Path) -> bool:
    """True for the one caller that made the marker: hooks of one event run side by
    side."""
    try:
        marker.touch(exist_ok=False)
    except OSError:
        return False
    return True


def close_cycle(ws: Workspace, agent: str) -> None:
    """A compaction ended: the agent is owed a new brief, and what was said of its
    context no longer holds."""
    for path in (ws.compacting_path(agent), ws.briefed_path(agent)):
        path.unlink(missing_ok=True)
    if agent == "main":
        ws.full_path.unlink(missing_ok=True)
        ws.compact_path.unlink(missing_ok=True)


def project_dir(event: dict) -> str:
    for value in (os.environ.get("CLAUDE_PROJECT_DIR"), event.get("cwd")):
        if isinstance(value, str) and value.strip():
            return value.strip().rstrip("/") or "/"
    return str(Path.cwd())


def answer(hook_event: str, **fields: object) -> None:
    sys.stdout.write(
        json.dumps({"hookSpecificOutput": {"hookEventName": hook_event, **fields}})
    )


def deliver_context(hook_event: str, text: str) -> None:
    """The channel into a turn the hook does not block; a blocked expansion carries only
    its reason."""
    answer(hook_event, additionalContext=text)


def command_text(event: dict) -> str:
    return str(event.get("command_args") or "").strip()


def launched_anchor(event: dict) -> tuple[str | None, Path | None]:
    """The anchor a launch gives, and the file it named in place of the text. A word
    that can only have meant a file and names none gives no anchor."""
    text = command_text(event)
    word = text.removeprefix("@")
    path = Path(project_dir(event), os.path.expanduser(word))
    try:
        if "\n" not in word and path.is_file():
            return path.read_text().strip(), path
    except OSError, UnicodeDecodeError:
        pass
    if re.fullmatch(r"\S*/\S*|\S+\.md", word):
        return None, path
    return text, None


def block_expansion(reason: str) -> None:
    """The turn is erased: the skill body never says what did not happen, and no state
    is touched."""
    sys.stdout.write(json.dumps({"decision": "block", "reason": reason}))
    sys.exit(0)


def project_settings(event: dict) -> dict:
    try:
        return json.loads(
            (Path(project_dir(event)) / ".claude" / "settings.json").read_text()
        )
    except OSError, json.JSONDecodeError:
        return {}


def unmet_prerequisites(event: dict) -> list[str]:
    """Effective values where there are any: a setting written but not yet in force
    reads as unmet. Compaction has no runtime sign, so its declaration is read."""
    settings = project_settings(event)
    try:
        depth = int(os.environ.get(SPAWN_DEPTH_ENV, ""))
    except ValueError:
        depth = 0
    return [
        fix
        for ok, fix in (
            (depth >= SPAWN_DEPTH_MIN, NESTED_FIX),
            (settings.get("autoCompactEnabled") is True, COMPACT_FIX),
            (event.get("permission_mode") == "bypassPermissions", MODE_FIX),
        )
        if not ok
    ]


def append_log_entry(log_path: Path, header: str, body: str) -> None:
    timestamp = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(log_path, "a") as f:
        f.write(f"[[ {header} - {timestamp} ]]\n\n{body}\n\n")


def candidates_pending(ws: Workspace) -> bool:
    try:
        return (
            ws.candidates_path.exists() and ws.candidates_path.read_text().strip() != ""
        )
    except OSError, UnicodeDecodeError:
        return False


def read_anchor(ws: Workspace) -> str:
    try:
        return ws.anchor_path.read_text()
    except OSError:
        return ""


def main_memory(ws: Workspace) -> Path:
    return ws.memory_at(named_memory(read_anchor(ws)))


def memory_of(ws: Workspace, event: dict) -> Path:
    """A place the anchor names is the main agent's alone."""
    return ws.memory_path if event.get("agent_id") else main_memory(ws)


def inbox_of(ws: Workspace, anchor: str) -> Path | None:
    named = named_inbox(anchor)
    return ws.at(named) if named else None


def take_arrivals(ws: Workspace, anchor: str, room: int = CONTEXT_CAP) -> str:
    """What is due in the inbox, oldest first, or "". A taken file waits under a dot
    until the turn that got it has ended: a session that dies before loses nothing."""
    inbox = inbox_of(ws, anchor)
    if inbox is None or not inbox.is_dir():
        return ""
    now, room, due = time.time(), room - 500, []
    for path in inbox.iterdir():
        try:
            if path.is_file() and path.name[0] != "." and path.stat().st_mtime <= now:
                due.append((path.stat().st_mtime, path))
        except OSError:
            continue
    entries = []
    for _, path in sorted(due):
        taken = path.with_name(f".taken-{uuid.uuid4().hex[:8]}-{path.name}")
        try:
            text = path.read_text(errors="replace").strip()
            if entries and len(utf16(text)) > 2 * room:
                break
            path.rename(taken)
        except OSError:
            continue
        entries.append((taken, cut_text(text, room)))
        room -= len(utf16(entries[-1][1])) // 2 + len(str(taken)) + 80
        if room <= 0:
            break
    return format_arrivals(entries, uuid.uuid4().hex[:8]) if entries else ""


def close_arrivals(ws: Workspace, anchor: str, *, back: bool = False) -> None:
    """The turn that got them has ended — or, with `back`, never did."""
    inbox = inbox_of(ws, anchor)
    if inbox is None or not inbox.is_dir():
        return
    for path in inbox.glob(".taken-*"):
        token, _, name = path.name.removeprefix(".taken-").partition("-")
        if not back:
            path.unlink(missing_ok=True)
        elif path.with_name(name).exists():
            path.rename(path.with_name(f"{name}-{token}"))
        else:
            path.rename(path.with_name(name))


def background_tasks(event: dict) -> list[dict]:
    return [t for t in event.get("background_tasks") or [] if isinstance(t, dict)]


def awaits_background(event: dict) -> bool:
    """Only what is documented to wake the session is waited for. Anything else is not:
    an early hold is better than a loop that stands still."""
    return any(
        t.get("type") in ("subagent", "workflow", "MCP task")
        or (t.get("type") == "shell" and t.get("status", "running") == "running")
        for t in background_tasks(event)
    )


def will_be_woken(event: dict) -> bool:
    """A monitor's end opens a turn too, so nothing has to watch over a resting loop."""
    return bool(event.get("session_crons")) or any(
        t.get("type") == "monitor" and t.get("status") == "running"
        for t in background_tasks(event)
    )


def may_rest(anchor: str, event: dict) -> bool:
    """Of the anchor and the event alone: the stop and the heartbeat hooks run side by
    side."""
    woken = will_be_woken(event) or bool(named_inbox(anchor))
    return woken and not awaits_background(event)


def worked_since_launch(ws: Workspace) -> bool:
    """Launch and resume are what stamps the active marker."""
    try:
        batch = ws.tool_batch_path.stat().st_mtime
        return batch >= ws.active_path.stat().st_mtime
    except OSError:
        return False


def own_command(ws: Workspace, entry: str) -> str:
    return f'"{RUNNER}" {entry} --data-dir "{ws.data_dir}" --session "{ws.session_id}"'


def compaction_due(ws: Workspace) -> bool:
    try:
        return ws.compact_path.read_text() == DUE
    except OSError:
        return False


def hand_hold(ws: Workspace, *, rest: bool) -> None:
    ws.asked_path.touch()
    sys.stderr.write(
        format_hold(
            now=datetime.now().astimezone(),
            memory_path=main_memory(ws),
            candidates_path=ws.candidates_path,
            end_command=own_command(ws, "end"),
            compact_command=own_command(ws, "compact-at-rest"),
            amended=ws.amended_path.exists(),
            may_rest=rest,
            full=ws.full_path.read_text() if ws.full_path.exists() else "",
        )
    )
    sys.exit(2)


def stop() -> None:
    """The loop's judgment of a stop (ARCHITECTURE.md draws it)."""
    event = read_event()
    ws = Workspace.from_env(event.get("session_id", ""))
    waiting = awaits_background(event)
    if not waiting:
        ws.amend_token_path.unlink(missing_ok=True)  # a rebalance is one turn
    if not ws.active_path.exists():
        sys.exit(0)
    ws.turn_path.unlink(missing_ok=True)
    anchor = read_anchor(ws)
    rest = may_rest(anchor, event)
    if not rest:
        ws.compact_path.unlink(missing_ok=True)
    close_arrivals(ws, anchor)
    if arrived := take_arrivals(ws, anchor):
        sys.stderr.write(arrived)
        sys.exit(2)
    if waiting:
        sys.exit(0)
    if compaction_due(ws):  # the call says that no matter is open
        ws.asked_path.touch()
    if rest and (ws.asked_path.exists() or worked_since_launch(ws)):
        sys.exit(0)
    hand_hold(ws, rest=rest)


def heartbeat_arm() -> None:
    """Leaves the timer of this turn's end, or only retires the older ones. Prints
    "session nonce seconds", then the inbox, for the runner, which does the sleeping
    and fires early when something is due there."""
    event = read_event()
    ws = Workspace.from_env(event.get("session_id", ""))
    if not ws.active_path.exists():
        sys.exit(0)
    nonce, seconds = uuid.uuid4().hex, HEARTBEAT_SECONDS
    failed = event.get("hook_event_name") == "StopFailure"
    anchor = read_anchor(ws)
    rests, inbox = not failed and may_rest(anchor, event), inbox_of(ws, anchor)
    if event.get("hook_event_name") == "SessionStart" and inbox is None:
        sys.exit(0)
    answered = ws.asked_path.exists() or compaction_due(ws)
    owes = rests and worked_since_launch(ws) and not answered
    if owes:
        nonce, seconds = QUESTION_NONCE + nonce, QUIET_SECONDS
    elif rests:
        nonce, seconds = QUESTION_NONCE + nonce, LISTEN_SECONDS
    ws.heartbeat_nonce_path.write_text(nonce)
    if owes or inbox or not rests:
        listen = f"\n{inbox}" if inbox else ""
        sys.stdout.write(f"{ws.session_id} {nonce} {seconds}{listen}")


def heartbeat_fire() -> None:
    """Wakes the session, unless a later turn's end took over. A third argument says
    that something arrived before the time was up."""
    if len(sys.argv) < 3:
        sys.exit(0)
    session_id, nonce, early = sys.argv[1], sys.argv[2], len(sys.argv) > 3
    ws = Workspace.from_env(session_id)
    try:
        current = ws.heartbeat_nonce_path.read_text()
    except OSError:
        sys.exit(0)
    if not ws.active_path.exists() or current != nonce:
        sys.exit(0)
    anchor = read_anchor(ws)
    under_way, question = ws.turn_path.exists(), nonce.startswith(QUESTION_NONCE)
    arrived = "" if under_way else take_arrivals(ws, anchor)
    if not arrived and (early or (question and under_way)):
        sys.exit(0)
    if not under_way:
        ws.woken_path.touch()
    if question and not arrived:
        hand_hold(ws, rest=True)
    sys.stderr.write(arrived or HEARTBEAT_NOTICE)
    sys.exit(2)


def resumed() -> None:
    """No turn is under way in a process that has just come back: what looks so is a
    dead one's."""
    event = read_event()
    ws = Workspace.from_env(event.get("session_id", ""))
    if ws.active_path.exists():
        ws.turn_path.unlink(missing_ok=True)
        close_arrivals(ws, read_anchor(ws), back=True)


def reanchor() -> None:
    """A subagent's compaction raises the event too, and a worker handed the anchor
    would take itself for the main agent."""
    event = read_event()
    ws = Workspace.from_env(event.get("session_id", ""))
    close_cycle(ws, agent_key(event))
    if event.get("agent_id") or not ws.active_path.exists():
        sys.exit(0)
    try:
        anchor = ws.anchor_path.read_text()
    except OSError:
        sys.exit(0)
    deliver_context(
        "SessionStart",
        format_anchor_notice(
            anchor,
            main_memory(ws),
            ws.candidates_path,
            amended=ws.amended_path.exists(),
            inbox=inbox_of(ws, anchor),
        ),
    )


def remember() -> None:
    """A hook of its own: the harness caps each hook's context by itself, so the memory
    costs the anchor no room. At a launch it runs beside the one that arms the loop, so
    it reads the anchor itself; where that one blocks, nothing of this is delivered."""
    event = read_event()
    ws = Workspace.from_env(event.get("session_id", ""))
    if at_launch := event.get("command_name") == "ploop:launch":
        named = named_memory(launched_anchor(event)[0] or "")
        memory = Path(project_dir(event), os.path.expanduser(named))
    elif event.get("agent_id") or not ws.active_path.exists():
        sys.exit(0)
    else:
        memory = main_memory(ws)
    if text := format_memory_text(memory):
        deliver_context("UserPromptExpansion" if at_launch else "SessionStart", text)


def compact_note() -> None:
    """The stdout is the harness's channel into the summary. A window-caused compaction
    is under way from here on, though its context may still work for a while."""
    event = read_event()
    ws = Workspace.from_env(event.get("session_id", ""))
    if not ws.active_path.exists():
        sys.exit(0)
    mark = ws.compacting_path(agent_key(event))
    try:
        if event.get("trigger") == "auto":
            mark.touch()
        else:
            mark.unlink(missing_ok=True)
    except OSError:
        pass
    sys.stdout.write(format_summary_note(memory_of(ws, event)))


def post_tool_batch() -> None:
    """Runs after every tool batch of every agent, ahead of its next request."""
    event = read_event()
    ws = Workspace.from_env(event.get("session_id", ""))
    if not ws.active_path.exists():
        sys.exit(0)
    if not event.get("agent_id"):
        try:
            ws.tool_batch_path.touch()
            ws.asked_path.unlink(missing_ok=True)
            if ws.compact_path.exists():
                if ws.compact_path.read_text() == CALLED:
                    ws.compact_path.write_text(DUE)
                else:
                    ws.compact_path.unlink()
        except OSError:
            pass
    agent = agent_key(event)
    due = ws.compacting_path(agent).exists() and claim(ws.briefed_path(agent))
    brief = format_prepare_notice(memory_of(ws, event)) if due else ""
    room = CONTEXT_CAP - len(utf16(brief)) // 2
    main = not event.get("agent_id")
    arrived = take_arrivals(ws, read_anchor(ws), room) if main else ""
    if brief or arrived:
        deliver_context("PostToolBatch", brief + arrived)


def prepare_command() -> None:
    event = read_event()
    if event.get("command_name", "") != "ploop:prepare-compact":
        sys.exit(0)
    ws = Workspace.from_env(event.get("session_id", ""))
    if not ws.unattended:
        block_expansion(NO_LOOP_TO_PREPARE)
    deliver_context("UserPromptExpansion", format_prepare_notice(main_memory(ws)))


def rebalance_command() -> None:
    """Only a typed command expands, so the token is the person's act."""
    event = read_event()
    if event.get("command_name", "") != "ploop:rebalance":
        sys.exit(0)
    ws = Workspace.from_env(event.get("session_id", ""))
    if not ws.anchor_path.exists():
        block_expansion(NO_LOOP_TO_REBALANCE)
    ws.amend_token_path.touch()
    records = {
        "anchor": ws.anchor_path,
        "loop log": ws.log_path,
        "loop memory": main_memory(ws),
        "transcript": event.get("transcript_path", ""),
    }
    deliver_context(
        "UserPromptExpansion",
        format_rebalance_brief(
            records=records,
            amend_command=own_command(ws, "amend-anchor"),
            focus=command_text(event),
        ),
    )


def amend_anchor() -> None:
    """Run by the main agent within a rebalance; refused outside one."""
    parser = argparse.ArgumentParser(prog="ploop-hook amend-anchor")
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--session", required=True)
    parser.add_argument("file")
    args = parser.parse_args()
    ws = Workspace(Path(args.data_dir), args.session)
    try:
        text = Path(args.file).read_text().strip()
    except OSError, UnicodeDecodeError:
        text = ""
    if not ws.amend_token_path.exists():
        refusal = NO_REBALANCE_OPEN
    elif not text:
        refusal = f"The amended anchor is empty or unreadable: {args.file}"
    elif fault := frontmatter_fault(text):
        refusal = fault
    else:
        refusal = ""
    if refusal:
        sys.stderr.write(refusal + "\n")
        sys.exit(1)
    ws.anchor_path.write_text(text)
    append_log_entry(
        ws.log_path,
        "Anchor amended",
        f"In a rebalance the user called, the anchor became:\n\n{text}",
    )
    ws.amended_path.touch()
    ws.amend_token_path.unlink(missing_ok=True)
    sys.stdout.write("The anchor is amended.\n")


def own_loop(entry: str) -> Workspace:
    """The armed loop whose main agent runs one of these commands."""
    parser = argparse.ArgumentParser(prog=f"ploop-hook {entry}")
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--session", required=True)
    args = parser.parse_args()
    ws = Workspace(Path(args.data_dir), args.session)
    if not ws.active_path.exists():
        sys.stderr.write(NO_ARMED_LOOP)
        sys.exit(1)
    return ws


def compact_at_rest() -> None:
    """hooks/gauge.ts compacts as the turn ends, if the call still stands."""
    own_loop("compact-at-rest").compact_path.write_text(CALLED)
    sys.stdout.write(COMPACTION_CALLED)


def end() -> None:
    ws = own_loop("end")
    ws.active_path.unlink()
    queue = ws.candidates_path if candidates_pending(ws) else None
    sys.stdout.write(format_end_notice(queue))


def guard() -> None:
    """A dialog in an unattended session is refused, never approved; one that could not
    be answered is logged."""
    event = read_event()
    ws = Workspace.from_env(event.get("session_id", ""))
    if not ws.unattended:
        sys.exit(0)
    tool = str(event.get("tool_name") or "tool")
    match event.get("hook_event_name"):
        case "PreToolUse" if tool == "EnterPlanMode":
            answer(
                "PreToolUse",
                permissionDecision="deny",
                permissionDecisionReason=PLAN_MODE_DENIAL,
            )
        case "PermissionRequest":
            message = (
                QUESTION_DENIAL
                if tool == "AskUserQuestion"
                else permission_denial(tool)
            )
            answer(
                "PermissionRequest", decision={"behavior": "deny", "message": message}
            )
        case "Elicitation":
            answer("Elicitation", action="decline")
        case "Notification":
            kind = event.get("notification_type", "")
            try:
                append_log_entry(
                    ws.log_path, "Stall", f"{kind}: {event.get('message', '')}"
                )
            except OSError:
                pass


def launch() -> None:
    """Blocks, changing nothing, over an armed loop, on an anchor it cannot read, and
    where the environment would not carry the loop. A file is read at every launch, so
    one that has changed since takes an armed loop over."""
    event = read_event()
    if event.get("command_name", "") != "ploop:launch":
        sys.exit(0)
    ws = Workspace.from_env(event.get("session_id", ""))
    armed = ws.active_path.exists()
    anchor, source = launched_anchor(event)
    if armed and source is None:
        block_expansion(
            "A loop is already active. Pause it with /ploop:off, then launch again."
        )
    if anchor is None:
        block_expansion(f"No anchor can be read at {source}.")
    if armed and anchor == read_anchor(ws):
        block_expansion("This loop is already active on that anchor as it stands.")
    if not anchor:
        block_expansion("The anchor is empty. Run it as /ploop:launch <anchor>.")
    if fault := frontmatter_fault(anchor):
        block_expansion(f"{fault} Fix the anchor and launch again.")
    if unmet := unmet_prerequisites(event):
        block_expansion(PREREQUISITE_HEADER + "\n\n" + "\n".join(unmet))
    if named := named_inbox(anchor):
        try:
            Path(project_dir(event), os.path.expanduser(named)).mkdir(
                parents=True, exist_ok=True
            )
        except OSError:
            block_expansion(f"The anchor's inbox cannot be a directory: {named}")
    ws.clear_marks()
    ws.memory_path.mkdir(parents=True, exist_ok=True)
    ws.log_path.write_text(f"[[ ANCHOR ]]\n\n{anchor}\n\n")
    ws.anchor_path.write_text(anchor)
    ws.project_path.write_text(project_dir(event))
    ws.active_path.touch()
    close_arrivals(ws, anchor, back=True)
    notice = format_launch_notice(
        main_memory(ws), ws.candidates_path, inbox_of(ws, anchor)
    )
    if source is not None:  # the command's own text holds the name alone
        notice += f"\n\nYour anchor, {source}:\n\n"
        notice += cut_text(anchor, CONTEXT_CAP - len(utf16(notice)) // 2)
    deliver_context("UserPromptExpansion", notice)


def off_command() -> None:
    event = read_event()
    if event.get("command_name", "") != "ploop:off":
        sys.exit(0)
    ws = Workspace.from_env(event.get("session_id", ""))
    if not ws.active_path.exists():
        block_expansion("No active loop to turn off.")
    ws.active_path.unlink(missing_ok=True)


def on_command() -> None:
    """Wakes a loop from any stall."""
    event = read_event()
    if event.get("command_name", "") != "ploop:on":
        sys.exit(0)
    ws = Workspace.from_env(event.get("session_id", ""))
    if not ws.anchor_path.exists():
        block_expansion("No loop to resume. Launch one with /ploop:launch <anchor>.")
    if unmet := unmet_prerequisites(event):
        block_expansion(PREREQUISITE_HEADER + "\n\n" + "\n".join(unmet))
    ws.asked_path.unlink(missing_ok=True)
    close_arrivals(ws, read_anchor(ws), back=True)
    ws.active_path.touch()
