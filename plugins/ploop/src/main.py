"""Main — ploop hook entry points (one per hooks.json event).

A hook is code and cannot call tools, so the loop is driven by feedback: stop()
blocks the main agent's stop (exit 2) and injects the standing round directive —
narrate the finished round, keep working, or convene the advisor.  The advisor
is the completion gate: only its verdict certifies completion.  An anchor that
declares its own end (frontmatter `end: own`) has no gate: its loop holds every
stop, never ends itself, and runs neither loop agent (decision 26); one that also
declares its own rest (`rest: own`) rests while something alive will wake it, and
is asked what remains once after work, when silence has fallen (decision 30).
The active
marker written at /ploop:launch gates the loop; the unattended guard is gated
by the session having launched at all (guard).

The loop ENDS through auto-termination — the advisor writes the completion
token or the deadline-closure token (phase -> converged), or two consecutive
anomalies trip the cap (a bare stop that left the directive unanswered, or an
advisor run that wrote no report) — and every such end has the main agent recap the loop log
(format_end_notice); that exposed end behavior is left untouched.  A working
stop is never an anomaly: the directive stands, the round advances, and the
main agent convenes the advisor on its own judgment.
The user PAUSES and RESUMES the loop with /ploop:off and /ploop:on: off drops
the active gate quietly so the next stop passes (exit 0, the round state
preserved for resume), on re-arms it so the next stop presents the directive
(exit 2).  off is the quiet counterpart to auto-termination — no end recap.

Prompt submission is otherwise a non-event for ploop — no hook here fires on a typed
user turn, task notification, or scheduled wakeup, so they all pass through an
armed loop untouched.  An ESC only cuts the turn (no hook fires on an interrupt
either): the loop stays armed and resumes at the next stop, so the way to pause
a running loop is ESC, then /ploop:off.  Both loop participants are unreliable
LLMs, so the first anomaly gets a corrective repeat (an empty advisor run is
retried; a bare stop is redirected to the advisor's authority, and that notice
is the one place the silent exit is disclosed) and a second consecutive anomaly
ends the loop.  See ARCHITECTURE.md for the loop design.

Hooks must never break the session: malformed events and missing files degrade
to exit 0 (allow the action).
"""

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
    deadline_status,
    format_advice_history,
    format_anchor_notice,
    format_directive,
    format_end_notice,
    format_hold,
    format_launch_notice,
    format_memory_text,
    format_prepare_notice,
    format_rebalance_brief,
    format_summary_note,
    frontmatter_fault,
    loop_kind,
    named_memory,
    own_end,
    own_rest,
)
from src.state import (
    ADVISING,
    CALLED,
    CONVERGED,
    DUE,
    FRESH,
    Workspace,
    load_ledger,
    save_ledger,
)

# Sentinels the advisor writes to end the loop, each carrying its honest cause:
# certified completion, or a deadline-expiry closure (which must never be dressed
# as completion — decision 20).  Checked with `in` so the signal survives any
# surrounding prose the model emits alongside it.
COMPLETION_TOKEN = "MISSION_COMPLETE_ENDING_THE_TURN"
EXPIRY_TOKEN = "DEADLINE_EXPIRED_ENDING_THE_TURN"

# Anomaly cap: the first anomaly gets one corrective repeat (an empty advisor run
# is retried, a bare stop is redirected to the advisor's authority); a second
# CONSECUTIVE anomaly of any kind ends the loop with an honest cause, beating a
# stalemate against the harness stop-block cap.  One counter resets to 0 on an
# audit round or a working stop, so it can't be dodged by alternating anomaly
# types — and since the loop ends resumable (/ploop:on), ending one anomaly
# sooner costs nothing.  The silent exit this cap implements is the main agent's
# emergency stop; it ends the loop WITHOUT a completion verdict and is disclosed
# only in the decline notice — never in the standing directive.
MAX_ANOMALIES = 2

# The harness's own records of each request — its system prompt, tools and
# parameters (2.1.300) — sit between the conversation's rows: a quarter of a
# transcript's bytes, and nothing the main agent did (measured 2026-12).  The
# round slice leaves them out by their line prefix: still a line cut.
REQUEST_RECORD_PREFIX = '{"type":"api-request'

# Prefixes for anomalous re-arms.  The retry notice tells the main agent the
# advisor's empty run was a malfunction, not a verdict.  The decline notice
# upholds the authority split — only the advisor certifies completion — and is
# the single place the silent exit is disclosed: after a first unanswered
# directive the second silence must be an informed signal, not an ambush, while
# the steady-state directive keeps the audit as the only visible exit.  An
# unconsumed token also arises when the user cuts a turn short (ESC), so the
# notice — like the failsafe's end cause — names no actor.
RETRY_NOTICE = (
    "The previous advisor run malfunctioned: it ended without writing its "
    "report file, so it rendered no verdict. That run is void. Invoke the "
    "advisor again.\n\n"
)
DECLINE_NOTICE = (
    "The authority to certify completion belongs to the advisor. Invoke the "
    "advisor: it will read what was said this round and judge whether the "
    "mission is complete. If this directive goes unanswered again, the loop "
    "will end without a completion verdict, resumable with /ploop:on.\n\n"
)

# Heartbeat — the human supervision pattern, mechanized (decision 19).  Every
# stop of an armed loop leaves a 3h timer behind (an asyncRewake Stop hook:
# the process outlives context compaction, and its exit 2 wakes even an idle
# session — official as of 2026-08; first measured in
# docs/research/asyncrewake-stop-hook-2026.md).  A fresh nonce per stop
# supersedes every older timer, so the heartbeat fires only after 3h WITHOUT a
# stop: an actively cycling loop never hears it, and a loop parked by
# background work that can never finish is woken for the audit below instead
# of sleeping forever.  Should the harness ever stop delivering the wake,
# behavior degrades to the pre-heartbeat status quo — no new harm.
HEARTBEAT_SECONDS = 10800

# The question an own-rest loop owes after work waits for this much silence
# (decision 30): events that come close together, and a talk, get one question at
# their end.  The longest whole minutes — the runner sleeps by the minute — that
# end inside the five-minute prompt cache, the shorter of the two lifetimes a
# session may have.  Its timer is the heartbeat's own, told apart by its nonce.
QUIET_SECONDS = 240
QUESTION_NONCE = "ask-"

HEARTBEAT_NOTICE = (
    "Heartbeat: 3 hours without a stop — this session has likely been asleep. "
    "Audit everything alive in the background: kill what can never finish (a "
    "wait on a dead producer, an orphaned process); relaunch bounded (`timeout "
    "N`) if still needed. Then continue the anchor — and keep any further "
    "waiting in a background shell (a bounded `until` loop), so the loop "
    "sleeps on the gate instead of stopping empty-handed.\n"
)


# ploop depends on non-obvious Claude Code settings, and a Claude Code release
# can flip a default out from under them — the nested-subagent default moved
# 5 (2.1.172) -> 1 (2.1.217) -> 3 (2.1.219) across three releases.  launch
# asserts each required setting and, if any is unmet, refuses to arm and names
# the settings.json fix, so a user who just updated Claude Code gets a fix list,
# not a silently degraded loop.  The depth pin is an environment contract for
# orchestration (mission workers delegate in trees), not a loop-machinery
# requirement — the loop itself closes at depth 1.  Harness capabilities
# themselves (e.g. asyncRewake) are not asserted: claude-automata assumes an
# auto-updated Claude Code (root canon, 결정 기록).  Extend the tuple in
# unmet_prerequisites as Claude Code changes require.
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

# A fact of the gate, not of the hold's wording: every session's agent listing
# still introduces the advisor as the loop's terminating authority (decision 26).
OWN_END_REFUSAL = (
    "This loop's anchor declares its own end — no narrator or advisor runs in it."
)

# The loop's own agents, by the names the harness reports — scoped, and the bare
# form SubagentStop has been observed to carry.
ADVISOR_TYPES = ("advisor", "ploop:advisor")
LOOP_AGENT_TYPES = (*ADVISOR_TYPES, "narrator", "ploop:narrator")

# Compaction preparation (decision 28).  Nothing here ever holds a compaction
# back: a PreCompact block is honored even when the request can no longer go
# out uncompacted, and that request then fails (2.1.334 bundle and the hooks
# reference — docs/research/compaction-gate-2026.md).  So the brief is sent
# ahead instead: once an agent's context comes within the margin of where it
# will be compacted — the engine's own figure where the gauge reads it
# (hooks/gauge.ts leaves the mark), else the size at which its model last
# compacted in this session.  The margin is an operating figure, not a derived
# one: 6% of a 1M window — the gauge holds the same.
PREPARE_MARGIN_TOKENS = 60_000
# An idle conversation is compacted about 54 minutes after its last request,
# before its one-hour prompt cache expires (changelog 2.1.299), far below the
# window; a compaction the window causes follows the agent's activity.  Only
# the latter says where the window is.
IDLE_GAP_SECONDS = 1800
# The transcript's tail is read for the last answered request — far enough to
# step over the request records the harness writes between two answers
# (2.1.300; tens of kilobytes each).  A longer stretch hides the answer and
# reads as no reading: image results, behind 1 tool batch in 86 of this
# machine's transcripts (measured 2026-12).
TRANSCRIPT_TAIL_BYTES = 1_000_000
USAGE_FIELDS = (
    "input_tokens",
    "cache_creation_input_tokens",
    "cache_read_input_tokens",
    "output_tokens",
)
NO_LOOP_TO_PREPARE = (
    "No loop was launched in this session — there is no loop memory to prepare."
)

# Rebalance (decision 29).  The anchor is the user's intent, so the loop never
# rewrites it on its own: an amendment needs the rebalance a person calls, and
# the kind of loop the anchor declares is not the rebalance's to change.
RUNNER = Path(__file__).resolve().parent.parent / "bin" / "ploop-hook"
NO_LOOP_TO_REBALANCE = (
    "No loop in this session to rebalance. Launch one with /ploop:launch <anchor>."
)
ANCHOR_CONCLUDED = (
    "The advisor concluded this anchor. Launch a new one with /ploop:launch <anchor>."
)
NO_REBALANCE_OPEN = (
    "No rebalance is open: the anchor is amended only within a rebalance the user"
    " calls (/ploop:rebalance)."
)
KIND_KEPT = (
    "A rebalance keeps the loop's kind: the frontmatter `end:` and `rest:` stay as"
    " launched. Another kind is another loop — launch it."
)

# Compaction at a quiet point (decision 31).
NO_REST_TO_COMPACT_IN = (
    "Nothing was called: only an armed loop whose anchor declares its own rest"
    " compacts at a quiet point."
)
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
    """Parse the hook event from stdin; malformed input or a read error allows
    the action (exit 0), so a hook never breaks the session."""
    try:
        return json.loads(sys.stdin.read())
    except json.JSONDecodeError, OSError:
        sys.exit(0)


def agent_key(event: dict) -> str:
    """The agent an event fired in, as a file-name part: a subagent's id, or
    "main" for the main conversation (whose events carry none)."""
    return re.sub(r"[^A-Za-z0-9_-]", "_", str(event.get("agent_id") or "")) or "main"


def loop_agent(event: dict) -> bool:
    """True iff the event fired in the advisor or the narrator — the loop's own
    agents keep no memory, so no brief or summary note is theirs."""
    return str(event.get("agent_type") or "") in LOOP_AGENT_TYPES


def agent_transcript(event: dict) -> Path:
    """The transcript of the agent an event fired in.  The event names the main
    session's; a subagent's sits beside it under the session's subagents
    directory, whatever its depth (the layout SubagentStop's
    agent_transcript_path documents).  A layout that drifted reads as no
    transcript: no brief, never a wrong one."""
    main = str(event.get("transcript_path") or "")
    agent = event.get("agent_id")
    if not agent or not main:
        return Path(main)
    return Path(main).with_suffix("") / "subagents" / f"agent-{agent}.jsonl"


def context_reading(
    transcript: Path, *, before_compaction: bool = False
) -> tuple[int, str] | None:
    """(context tokens, model) at the agent's last answered request, or None.

    The one place a hook reads message rows: the usage block the API returned
    with an assistant message — its input, cached and output tokens are the
    context the next request starts from.  The harness's own figure is in no
    hook's input, so this is an observed dependency (audit-harness-deps);
    whatever does not read as expected returns None, and the caller sends
    nothing.

    The transcript trails the conversation (measured 2026-12, 2.1.334): a row
    reaches the disk up to 100 ms after it is made, so the answer whose tool
    batch just ran is usually not there yet and the reading is one request
    behind — and after a compaction the last answer on disk is still the one
    the compaction took.  A compaction boundary therefore ends the search,
    nothing having been answered since, unless `before_compaction` asks for
    exactly that answer: the size the context had when it was compacted.
    """
    try:
        with open(transcript, "rb") as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - TRANSCRIPT_TAIL_BYTES))
            tail = f.read()
    except OSError:
        return None
    for line in reversed(tail.splitlines()):
        if b'"usage"' not in line and b'"compact_boundary"' not in line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict):
            continue
        if row.get("subtype") == "compact_boundary":
            if before_compaction:
                continue
            return None
        message = row.get("message")
        usage = message.get("usage") if isinstance(message, dict) else None
        if row.get("type") != "assistant" or not isinstance(usage, dict):
            continue
        tokens = sum(
            value
            for field in USAGE_FIELDS
            if isinstance(value := usage.get(field), int)
        )
        model = message.get("model")
        if tokens > 0 and isinstance(model, str):
            return tokens, model
    return None


def load_thresholds(ws: Workspace) -> dict:
    try:
        loaded = json.loads(ws.thresholds_path.read_text())
    except OSError, ValueError:
        return {}
    return loaded if isinstance(loaded, dict) else {}


def claim(marker: Path) -> bool:
    """Create `marker` if it does not exist — True for the one caller that made
    it, so parallel hooks of one event deliver a thing once."""
    try:
        marker.touch(exist_ok=False)
    except OSError:
        return False
    return True


def window_caused(event: dict) -> bool:
    """True iff the compaction a PreCompact event announces comes from the
    auto-compact window: automatic, and close on the agent's activity."""
    if event.get("trigger") != "auto":
        return False
    try:
        written = agent_transcript(event).stat().st_mtime
    except OSError:
        return False
    return time.time() - written < IDLE_GAP_SECONDS


def near_compaction(ws: Workspace, event: dict) -> bool:
    """True iff the agent's context has come within the margin of the size its
    model last compacted at in this session.  Unknown on either side is False."""
    reading = context_reading(agent_transcript(event))
    if reading is None:
        return False
    tokens, model = reading
    threshold = load_thresholds(ws).get(model)
    return isinstance(threshold, int) and tokens >= threshold - PREPARE_MARGIN_TOKENS


def close_cycle(ws: Workspace, event: dict) -> None:
    """A compaction ended this agent's cycle.  One the window caused
    (compact_note's mark) shows where its model compacts in this session: the
    last answer on record is the size the context had, and the next cycle's
    brief is measured against it.  The window itself is resolved by the harness
    from a flag, an environment variable, per-model and global settings and a
    default Anthropic retunes — observing its effect needs none of that.
    Whatever the compaction was, the agent is owed a new brief."""
    agent = agent_key(event)
    try:
        if ws.compacting_path(agent).exists() and (
            reading := context_reading(agent_transcript(event), before_compaction=True)
        ):
            tokens, model = reading
            ws.thresholds_path.write_text(
                json.dumps({**load_thresholds(ws), model: tokens})
            )
        ws.compacting_path(agent).unlink(missing_ok=True)
        ws.briefed_path(agent).unlink(missing_ok=True)
        if agent == "main":
            ws.full_path.unlink(missing_ok=True)
            ws.compact_path.unlink(missing_ok=True)
    except OSError:
        pass


def project_dir(event: dict) -> str:
    """The directory this loop belongs to — hooks get CLAUDE_PROJECT_DIR in
    their environment; the event's cwd and the process cwd are the fallbacks."""
    for value in (os.environ.get("CLAUDE_PROJECT_DIR"), event.get("cwd")):
        if isinstance(value, str) and value.strip():
            return value.strip().rstrip("/") or "/"
    return str(Path.cwd())


def answer(hook_event: str, **fields: object) -> None:
    """Emit the event-specific decision (hookSpecificOutput) — the one JSON shape
    every hook here answers in."""
    sys.stdout.write(
        json.dumps({"hookSpecificOutput": {"hookEventName": hook_event, **fields}})
    )


def deliver_context(hook_event: str, text: str) -> None:
    """Ride `text` into the current turn as additionalContext.

    The hook's only channel into a turn it does not block: the text lands
    alongside the turn's own content — the expanded skill body at launch, the
    compaction summary at re-anchoring — so it is in context before the model's
    next action instead of waiting for a stop.  Mutually exclusive with
    block_expansion — a blocked turn is erased and carries only its reason.
    """
    answer(hook_event, additionalContext=text)


def command_text(event: dict) -> str:
    """What a slash command was given, verbatim.  The arguments ride the event
    as one JSON string (hooks reference), so multi-line text with quotes or
    `$` arrives intact."""
    return str(event.get("command_args") or "").strip()


def block_expansion(reason: str) -> None:
    """Deny a slash-command expansion (decision: block).

    The turn is erased before submission: the skill body never enters context,
    the reason is shown to the user only, and no state is touched — a live loop
    survives its own guard.
    """
    sys.stdout.write(json.dumps({"decision": "block", "reason": reason}))
    sys.exit(0)


def project_settings(event: dict) -> dict:
    """The project .claude/settings.json as a dict; unreadable/malformed -> {}.

    The launch assertion reads (never writes) it to check the compaction
    toggle, which has no runtime signal a hook could read instead.
    """
    try:
        return json.loads(
            (Path(project_dir(event)) / ".claude" / "settings.json").read_text()
        )
    except OSError, json.JSONDecodeError:
        return {}


def unmet_prerequisites(event: dict) -> list[str]:
    """ploop's Claude Code prerequisites the environment fails to satisfy.

    Each entry is a fix line; empty means all are met.  Nested-subagent depth is
    read from os.environ and the permission mode from the event — both effective
    values, so a settings.json edit not yet applied by a restart still reads as
    unmet, and a mode a repository's settings merely declare (which the harness
    ignores there) never passes.  The compaction toggle has no runtime signal,
    so it is read from the project settings.json, whose declaration also
    outranks a user-scope `false`.  Extend the tuple to assert a new
    requirement — one the loop cannot stand without (decision 18).
    """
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
    """The loop log's one entry shape — every entry kind renders through it, so
    they can never drift apart."""
    timestamp = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(log_path, "a") as f:
        f.write(f"[[ {header} - {timestamp} ]]\n\n{body}\n\n")


def write_round_entry(log_path: Path, round_number: int, narration: str) -> None:
    """Append one round's narration to the loop log (the flight recorder).

    Rounds are stop-to-stop time slices; a round's narration is produced by the
    narrator the main agent runs at the start of the NEXT round, so each entry
    lands one stop behind the round it narrates.  launch() starts the file with
    the anchor text; the finished log outlives the anchor so the whole turn
    stays reconstructable after any compaction.
    """
    append_log_entry(log_path, f"Round {round_number}", narration)


def write_audit_entry(log_path: Path, audit_number: int, report: str) -> None:
    """Append one audit report to the loop log.

    Appended at the stop that reads it, one position ahead of the narration of
    the round that convened it — the report opens with its own findings and the
    following round's narration describes the response, so the skew reads
    cleanly without buffering.  Ending tokens are machinery and never enter the
    log — an ending report is logged with its token lines stripped.
    """
    append_log_entry(log_path, f"Audit {audit_number}", report)


def token_line(advice: str, token: str) -> bool:
    """True iff a line of the report is exactly the token.

    Machinery must be deliberate: a report may legitimately discuss the token
    strings (the instruction teaches them), so prose that merely mentions one
    is not a verdict — only a line the advisor wrote alone is.
    """
    return any(line.strip() == token for line in advice.splitlines())


def strip_token_lines(advice: str) -> str:
    """The report without its token lines — what an ending report leaves in the log."""
    kept = [
        line
        for line in advice.splitlines()
        if line.strip() not in (COMPLETION_TOKEN, EXPIRY_TOKEN)
    ]
    return "\n".join(kept).strip()


def candidates_pending(ws: Workspace) -> bool:
    """True iff the candidates queue holds anything.

    Emptiness is decided here in code — the advisor prompt names the queue only
    on True, so a loop that never queues candidates keeps its advisor prompt
    free of the promotion domain; any read failure counts as empty (a hook
    never breaks the session).
    """
    try:
        return (
            ws.candidates_path.exists() and ws.candidates_path.read_text().strip() != ""
        )
    except OSError, UnicodeDecodeError:
        return False


def end_loop(ws: Workspace, ledger: dict, cause: str, *, converged: bool) -> None:
    """Terminate the loop: drop the active gate and inject the end notice — the
    main agent reports the end and its cause to the user, with a recap of the
    loop log (the one complete record) and a candidates-drain directive when the
    queue still holds entries.

    Every automatic exit lands here with an honest cause — the advisor's
    completion verdict, or a second consecutive anomaly; there is no round cap.
    converged sets the phase: CONVERGED marks the anchor FINISHED (the advisor
    certified completion — /ploop:on refuses it), while an anomaly end stays
    ADVISING (an unfinished anchor /ploop:on can resume) and is never dressed as
    completion — the silent exit ends the loop without a verdict.  Everything
    else in the ledger is preserved by the merge — round_start_line included, so
    a resumed anomaly end keeps the real slice offset.  The active marker is
    dropped, so the next stop passes.
    """
    save_ledger(
        ws.ledger_path, {**ledger, "phase": CONVERGED if converged else ADVISING}
    )
    ws.active_path.unlink(missing_ok=True)
    sys.stderr.write(
        format_end_notice(
            cause,
            log_path=ws.log_path if ws.log_path.exists() else None,
            candidates_path=ws.candidates_path if candidates_pending(ws) else None,
        )
    )
    sys.exit(2)


def read_anchor(ws: Workspace) -> str:
    """The loop's anchor — launch records it and only a rebalance amends it,
    never its kind (decision 29), so the kind holds for the loop's life.
    Unreadable reads as empty: no deadline, no own end."""
    try:
        return ws.anchor_path.read_text()
    except OSError:
        return ""


def main_memory(ws: Workspace) -> Path:
    """Where the main agent keeps the loop's memory (decision 27)."""
    return ws.memory_at(named_memory(read_anchor(ws)))


def memory_of(ws: Workspace, event: dict) -> Path:
    """The memory of the agent an event fired in.  A place the anchor names is the
    main agent's alone: a page laid before one agent is not written by many."""
    return ws.memory_path if event.get("agent_id") else main_memory(ws)


def read_transcript_lines(transcript_path: str) -> list[str]:
    """The transcript's lines (append-only, so line numbers stay valid).

    Unreadable → empty, so the round slice is empty and the narrator reports no
    actions — graceful, never a crash.
    """
    try:
        with open(transcript_path) as f:
            return f.readlines()
    except OSError:
        return []


def write_round_slice(lines: list[str], round_start: int, out_path: Path) -> None:
    """Cut this round's own lines [round_start .. end] into out_path for the narrator.

    A pure line range, no message parsing: round_start is where the round began
    and the transcript end is this stop (the next directive has not been appended
    yet), so the slice is exactly the round — less the harness's request
    records.  The narrator analyzes the whole file — no offsets, no
    boundary-finding.
    """
    out_path.write_text(
        "".join(
            line
            for line in lines[round_start - 1 :]
            if not line.startswith(REQUEST_RECORD_PREFIX)
        )
    )


def worked_since_arm(ws: Workspace) -> bool:
    """True iff the main agent ran a tool batch since the directive last armed —
    or it cannot be told.

    A bare stop is a round with no tool call: the directive's first step is a
    tool call, so none means it went unanswered — the same line the harness
    draws for its stop-block cap, which resets "each time Claude calls a tool"
    (hooks reference).  post_tool_batch stamps the marker at every tool batch
    of the main agent; the audit token is rewritten at every arm and is still
    there when no advisor was convened.  A loop whose marker was never made —
    the hook never fired — is not judged: fail toward patience, never toward a
    false end.  Transcript lines no longer tell the two apart (decision 24).
    """
    try:
        batch = ws.tool_batch_path.stat().st_mtime
        return batch >= ws.advisor_token_path.stat().st_mtime
    except OSError:
        return True


def arm_round(
    ws: Workspace,
    *,
    anchor: str,
    lines: list[str],
    round_start: int,
    notice: str = "",
) -> None:
    """Arm the next round and end the hook (exit 2).

    Cuts this round's transcript slice into round_path for the narrator, clears
    both handoff channels so an absent file at the next stop unambiguously means
    its agent wrote nothing, sets the single-use audit token, and injects the
    standing directive — prefixed by `notice` on an anomalous re-arm.
    """
    write_round_slice(lines, round_start, ws.round_path)
    directive = format_directive(
        anchor_path=ws.anchor_path,
        round_path=ws.round_path,
        log_path=ws.log_path,
        advice_history_path=ws.advice_history_path,
        advice_path=ws.advice_path,
        narration_path=ws.narration_path,
        memory_path=main_memory(ws),
        candidates_path=ws.candidates_path,
        candidates_pending=candidates_pending(ws),
        deadline=deadline_status(anchor, datetime.now().astimezone()),
        amended=ws.amended_path.exists(),
    )
    ws.advice_path.unlink(missing_ok=True)
    ws.narration_path.unlink(missing_ok=True)
    ws.advisor_stopped_path.unlink(missing_ok=True)
    ws.advisor_token_path.touch()
    sys.stderr.write(notice + directive)
    sys.exit(2)


def background_tasks(event: dict) -> list[dict]:
    """What a stop's input says is alive in the background — empty when it does
    not say (the field is absent while the task registry is unreachable)."""
    return [t for t in event.get("background_tasks") or [] if isinstance(t, dict)]


def awaits_background(event: dict) -> bool:
    """True iff a stop should wait on background work instead of being answered.

    The directive is presented only when foreground AND background are both
    empty.  Foreground-empty is the Stop itself; background-empty is read from
    the `background_tasks` input (hooks reference, Stop input — present
    whenever the task registry is reachable).  Gate exactly the types whose
    completion is guaranteed to wake the session: subagent, workflow, MCP task
    and running shell all wait silently.  Every other type (a monitor's end is
    not the loop's work done; a teammate and a cloud session promise no
    return), a shell past running, and an unreachable registry pass: stalling
    the loop is worse than an early directive.  Any sleep this gate allows is
    bounded by the heartbeat (decision 19).
    """
    return any(
        t.get("type") in ("subagent", "workflow", "MCP task")
        or (t.get("type") == "shell" and t.get("status", "running") == "running")
        for t in background_tasks(event)
    )


def will_be_woken(event: dict) -> bool:
    """True iff something alive will start the session's next turn: a running
    monitor — each line it prints does, and so does its end, whatever ends it —
    or a scheduled wakeup (`session_crons`).  Who started the monitor makes no
    difference: one that expires wakes the session by expiring, and the stop of
    that turn counts anew, so no rest outlives what was to end it (measured
    2026-12, docs/research/session-wake-sources-2026.md)."""
    return bool(event.get("session_crons")) or any(
        t.get("type") == "monitor" and t.get("status") == "running"
        for t in background_tasks(event)
    )


def may_rest(anchor: str, event: dict) -> bool:
    """True iff the loop may rest at this turn end (decision 30): its anchor
    leaves that to it, nothing is awaited in the background, and something will
    wake the session.  A function of the anchor and the event alone — the stop
    and the heartbeat, two hooks of one event, run side by side."""
    return own_rest(anchor) and not awaits_background(event) and will_be_woken(event)


def worked_since_launch(ws: Workspace) -> bool:
    """True iff the main agent ran a tool batch since the loop was launched or
    last resumed — the two acts that stamp the active marker."""
    try:
        batch = ws.tool_batch_path.stat().st_mtime
        return batch >= ws.active_path.stat().st_mtime
    except OSError:
        return False


def own_command(ws: Workspace, entry: str) -> str:
    """The Bash call by which the main agent reaches an entry of its loop."""
    return f'"{RUNNER}" {entry} --data-dir "{ws.data_dir}" --session "{ws.session_id}"'


def compaction_due(ws: Workspace) -> bool:
    """True iff the main agent called for a compaction and did nothing since."""
    try:
        return ws.compact_path.read_text() == DUE
    except OSError:
        return False


def hand_hold(ws: Workspace, anchor: str, rest: bool | None) -> None:
    """Hand an own-end loop's stop back with the hold, and end the hook (exit 2).
    An own-rest loop — `rest` not None — is thereby asked."""
    if rest is not None:
        ws.asked_path.touch()
    sys.stderr.write(
        format_hold(
            memory_path=main_memory(ws),
            candidates_path=ws.candidates_path,
            deadline=deadline_status(anchor, datetime.now().astimezone()),
            amended=ws.amended_path.exists(),
            may_rest=rest,
            full=ws.full_path.read_text() if ws.full_path.exists() else "",
            compact_command=own_command(ws, "compact-at-rest"),
        )
    )
    sys.exit(2)


def stop() -> None:
    """Stop hook: record the flight, judge the round, then end the loop or arm the next.

    Fires on every main-session stop; the active marker gates it (a converged or
    paused loop has no active marker, so it just passes).  Past the background
    gate, an anchor that declares its own end gets the hold and nothing else —
    no judging, no state (decision 26).  Otherwise the phase gates the judging:
    only an "advising" round has anything to read — the first stop after
    a launch or resume ("fresh") arms without judging, and its absent token must
    not read as consumed.  Per advising stop, in order: the narration the main
    agent produced for the previous round is appended to the loop log (the
    flight recorder); then advice.md — the advisor's sole output channel — is
    read, and honored only when the audit token was consumed (an unwritten-by-
    the-advisor report is no verdict): a report becomes an audit-history entry
    and a log entry, and only an explicit token — completion, or deadline
    closure — ends the loop (phase -> converged).  The token state splits the
    rest three ways: consumed with no report is a
    malfunctioned advisor run (the protocol demands a Write even to certify),
    retried behind the retry notice; unconsumed with a tool batch since the arm
    is a WORKING stop — the normal case, no anomaly, the directive simply stands
    again; unconsumed with none is a bare stop — an unanswered directive —
    re-armed once behind the authority notice (which discloses the silent exit),
    with a second consecutive anomaly of any kind ending the loop as the
    emergency stop.  Arming injects the standing directive via exit 2.
    """
    event = read_event()
    ws = Workspace.from_env(event.get("session_id", ""))

    # A rebalance is one turn: its authority to amend the anchor ends at the
    # stop that ends the turn — armed or paused — not at one that only waits on
    # background work (decision 29).
    waiting = awaits_background(event)
    if not waiting:
        ws.amend_token_path.unlink(missing_ok=True)

    if not ws.active_path.exists():
        sys.exit(0)
    ws.turn_path.unlink(missing_ok=True)
    anchor = read_anchor(ws)
    if not may_rest(anchor, event):
        ws.compact_path.unlink(missing_ok=True)

    # Loops launched before provenance recording, or before the memory existed,
    # converge here: every stop of an active loop backfills the launch
    # directory docent scopes by, and the memory with the queue moved into it.
    if not ws.project_path.exists():
        ws.project_path.write_text(project_dir(event))
    ws.adopt_memory()

    if waiting:
        sys.exit(0)

    # Nothing to certify: no slice, ledger, token or count, so no stop can end
    # an own-end loop — /ploop:off or the session's end does.  An own-rest loop
    # that was asked and has done nothing since has answered: the stop passes,
    # the loop still armed.  So does a stop after work — what it owes is asked
    # once silence falls (heartbeat_arm).  A loop launched or resumed that did
    # nothing is asked at once: that was a call to work.  A call to compact says
    # that no matter is open: it has answered the question, too.
    if own_end(anchor):
        rest = may_rest(anchor, event) if own_rest(anchor) else None
        if compaction_due(ws):
            ws.asked_path.touch()
        if rest and (ws.asked_path.exists() or worked_since_launch(ws)):
            sys.exit(0)
        hand_hold(ws, anchor, rest)

    ledger = load_ledger(ws.ledger_path)
    phase = ledger["phase"]
    advice_history = ledger["advice_history"]
    anomalies = ledger["anomalies"]
    round_number = ledger["round"]
    # Start line of the round ending at this stop — the narrator's slice begins
    # here.  A "fresh" launch/resume round covers the work so far (defaults to 1).
    round_start = ledger["round_start_line"]
    lines = read_transcript_lines(event.get("transcript_path", ""))

    # An advisor is still in flight (PreToolUse set the marker; SubagentStop, its
    # sole clearer, hasn't fired): re-arming would cascade a second advisor,
    # so wait — the loop resumes when the advisor stops.
    if ws.advisor_running_path.exists():
        sys.exit(0)

    notice = ""
    if phase == ADVISING:
        # Flight recorder first: the narration of the previous round, produced
        # by the narrator the main agent ran this round.  Absent means the relay
        # was skipped — the round goes unnarrated (degrade, not an anomaly).
        narration = (
            ws.narration_path.read_text().strip() if ws.narration_path.exists() else ""
        )
        if narration:
            write_round_entry(ws.log_path, max(round_number - 1, 0), narration)

        # Only a run the gate admitted can render a verdict: the directive
        # exposes the report path, so a report sitting there without provenance
        # was not written by the advisor (the main agent, or a worker, wrote it)
        # and self-certification must not pass the gate — such a file is ignored
        # and cleared at the arm.  Provenance has two independent sources, so
        # one drifting hook cannot strand the loop unclosable: PreToolUse
        # consumed the audit token, or SubagentStop observed an advisor finish
        # this round.  Past the in-flight guard the advisor has finished, so
        # provenance with an absent report means it wrote nothing — a
        # malfunction, not a verdict.  An ending token counts only as a line
        # written alone (prose may mention the strings); expiry is checked
        # first so an ambiguous double-token report is never dressed as
        # certified completion, and the ending report's prose — its rationale,
        # the expiry's unmet summary — is logged (token lines stripped) before
        # the loop ends, or the closure's reasons would survive nowhere.
        advisor_invoked = not ws.advisor_token_path.exists()
        advisor_ran = advisor_invoked or ws.advisor_stopped_path.exists()
        advice = ws.advice_path.read_text().strip() if ws.advice_path.exists() else ""
        if advisor_ran and advice:
            ending = None
            if token_line(advice, EXPIRY_TOKEN):
                ending = "the deadline expired — the advisor closed the mission"
            elif token_line(advice, COMPLETION_TOKEN):
                ending = "the advisor confirmed the mission complete"
            if ending:
                report = strip_token_lines(advice)
                if report:
                    write_audit_entry(ws.log_path, len(advice_history) + 1, report)
                end_loop(ws, ledger, ending, converged=True)
            advice_history = [*advice_history, advice]
            write_audit_entry(ws.log_path, len(advice_history), advice)
            anomalies = 0
        elif advisor_ran:  # a malfunction: ran, wrote nothing
            anomalies += 1
            if anomalies >= MAX_ANOMALIES:
                end_loop(
                    ws,
                    ledger,
                    "two consecutive anomalous rounds (in this one the advisor"
                    " finished without writing its report)",
                    converged=False,
                )
            notice = RETRY_NOTICE
        else:
            # No audit this round.  A tool batch since the arm = a working
            # stop — the normal case; none = a bare stop, the unanswered
            # directive the failsafe exists for (worked_since_arm).
            if not worked_since_arm(ws):
                anomalies += 1
                if anomalies >= MAX_ANOMALIES:
                    end_loop(
                        ws,
                        ledger,
                        "two consecutive anomalous rounds (in this one the"
                        " directive went unanswered) — no completion verdict"
                        " was issued",
                        converged=False,
                    )
                notice = DECLINE_NOTICE
            else:
                anomalies = 0

    # Arm the next round.  arm_round cuts the just-completed round
    # [round_start .. end] into round_path for the narrator — a contiguous slice
    # no interjection can truncate.  The next round starts just past the current
    # transcript end (this stop's directive has not been injected yet), so record
    # that as its start line — but only when the transcript actually read (else
    # freeze it, or an empty read would reset the offset to 1 and slice the whole
    # session).
    ws.advice_history_path.write_text(format_advice_history(advice_history))
    save_ledger(
        ws.ledger_path,
        {
            **ledger,
            "phase": ADVISING,
            "advice_history": advice_history,
            "anomalies": anomalies,
            "round": round_number + 1,
            "round_start_line": len(lines) + 1 if lines else round_start,
        },
    )
    arm_round(ws, anchor=anchor, lines=lines, round_start=round_start, notice=notice)


def pre_tool_use() -> None:
    """PreToolUse hook (matcher: Agent): gate the main agent's loop agents.

    Allow an Agent(ploop:advisor) call only when the single-use audit token a
    Stop hook armed is present — consuming it and marking the advisor in flight,
    so a stop while it runs (e.g. pushed to the background) won't re-arm.  The
    token authorizes one audit per round; a second call in the same round, or a
    call before the first directive armed, is denied so the channel stays clean.
    The narrator is a read-only leaf and passes ungated — except in an armed
    own-end loop, which refuses both loop agents and writes nothing (decision
    26).  Outside an active loop the gate stays out of the way.  The match is
    exact — the registered scoped names the directive spells out — so a
    delegated worker whose type merely contains "advisor" is neither denied nor
    allowed to consume the token.
    """
    event = read_event()
    tool_input = event.get("tool_input") or {}
    subagent_type = (
        tool_input.get("subagent_type", "") if isinstance(tool_input, dict) else ""
    )
    if subagent_type not in ("ploop:advisor", "ploop:narrator"):
        sys.exit(0)
    ws = Workspace.from_env(event.get("session_id", ""))
    if not ws.active_path.exists():
        sys.exit(0)
    if own_end(read_anchor(ws)):
        sys.stderr.write(OWN_END_REFUSAL)
        sys.exit(2)
    if subagent_type == "ploop:narrator":
        sys.exit(0)
    if ws.advisor_token_path.exists():
        ws.advisor_token_path.unlink()
        ws.advisor_running_path.touch()
        sys.exit(0)
    sys.stderr.write(
        "The advisor cannot be convened now: one audit per round, authorized "
        "by the round directive."
    )
    sys.exit(2)


def heartbeat_arm() -> None:
    """First phase of the heartbeat timer: arm the silence watch, or decline.

    Every end of a turn arms it — a stop, and a turn the API failed
    (StopFailure: an outage, a usage limit), which fires no Stop and would
    otherwise leave the loop with no timer once the last one has fired.

    Runs briefly under the wrapper's heartbeat branch, which owns the 3h
    residency itself (sleeping python-under-uv would keep uv resident for the
    whole interval).  For an armed loop this records a fresh nonce —
    superseding every older timer — and prints the wrapper's handoff line
    ("session nonce seconds"); outside an armed loop it prints nothing, and
    the wrapper stands down without sleeping.  So it does at a stop where the
    loop may rest: the nonce alone is written, which retires the older timers,
    and what is alive to wake the session has the watch (decision 30) — unless
    the loop worked since it was last asked, and the question waits out
    QUIET_SECONDS of silence.  A turn the API failed answered nothing, and
    always leaves a timer.
    """
    event = read_event()
    ws = Workspace.from_env(event.get("session_id", ""))
    if not ws.active_path.exists():
        sys.exit(0)
    nonce, seconds = uuid.uuid4().hex, HEARTBEAT_SECONDS
    failed = event.get("hook_event_name") == "StopFailure"
    rests = not failed and may_rest(read_anchor(ws), event)
    answered = ws.asked_path.exists() or compaction_due(ws)
    owes = rests and worked_since_launch(ws) and not answered
    if owes:
        nonce, seconds = QUESTION_NONCE + nonce, QUIET_SECONDS
    ws.heartbeat_nonce_path.write_text(nonce)
    if owes or not rests:
        sys.stdout.write(f"{ws.session_id} {nonce} {seconds}")


def heartbeat_fire() -> None:
    """Second phase of the heartbeat timer: wake the session or stand down.

    Runs once the interval of the turn end that armed it is over, unless the
    wrapper saw that nonce replaced first (bin/ploop-hook).  Stands down
    (exit 0) when the loop ended or paused (active marker gone) or a later turn
    end wrote a newer nonce — its own timer owns the watch.  Otherwise the
    session was silent for the whole interval: exit 2 delivers HEARTBEAT_NOTICE
    as the wake (asyncRewake), and the woken turn's own end — a stop, or
    another failure while the API still refuses — arms the next timer.  A timer
    that carried a question delivers the hold instead — the loop is asked, and
    answering it without a tool call lets it rest — and stands down as well when
    the main agent sent a request since: that turn's end asks or leaves a new
    timer, and a question never lands in the middle of work.
    """
    if len(sys.argv) < 3:
        sys.exit(0)
    session_id, nonce = sys.argv[1], sys.argv[2]
    ws = Workspace.from_env(session_id)
    try:
        current = ws.heartbeat_nonce_path.read_text()
    except OSError:
        sys.exit(0)
    if not ws.active_path.exists() or current != nonce:
        sys.exit(0)
    if nonce.startswith(QUESTION_NONCE):
        if ws.turn_path.exists():
            sys.exit(0)
        hand_hold(ws, read_anchor(ws), rest=True)
    sys.stderr.write(HEARTBEAT_NOTICE)
    sys.exit(2)


def reanchor() -> None:
    """SessionStart hook (matcher: compact): re-anchor the main agent after compaction.

    Compaction is the one event that can push the anchor out of the main
    agent's context, and the SessionStart it raises is the hook's channel back
    in: for an armed loop the launch's own delivery (the loop's kind, the
    memory and queue addresses) and the anchor's full text ride additionalContext
    straight into the rebuilt context, right behind the compaction summary
    (mechanism 2) — the delivery first, so it survives the harness cutting a
    long context to a preview.  No round has to arm first, so a loop sleeping
    on the background gate is re-anchored the moment its context is rebuilt.
    Outside an armed loop the hook is silent.

    The event fires for a subagent's compaction too, carrying its agent_id
    (2.1.323): the anchor is the main agent's, and a worker handed it would
    take itself for the loop's main.  Either agent's compaction closes its
    cycle here (close_cycle, decision 28).
    """
    event = read_event()
    ws = Workspace.from_env(event.get("session_id", ""))
    close_cycle(ws, event)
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
        ),
    )


def remember() -> None:
    """SessionStart hook (matcher: compact): lay the text of the memory the anchor
    names before the main agent again (decision 27).

    A hook of its own beside reanchor: the harness caps each hook's context by
    itself, so neither the anchor nor the memory costs the other its room.
    Silent outside an armed loop, for a subagent, and where the anchor names no
    memory or names a directory.
    """
    event = read_event()
    ws = Workspace.from_env(event.get("session_id", ""))
    if event.get("agent_id") or not ws.active_path.exists():
        sys.exit(0)
    if text := format_memory_text(main_memory(ws)):
        deliver_context("SessionStart", text)


def subagent_stop() -> None:
    """SubagentStop hook: clears the in-flight marker, records the run.

    Paired with PreToolUse setting it, the running marker tells stop() an
    advisor is still in flight; narrator and other subagent stops are ignored.
    The stop payload has been observed carrying the bare agent name as well as
    the scoped one, so both forms match — a missed clear would strand the
    in-flight marker and stall the loop; a merely-containing name (a delegated
    worker) must not match, or the next stop re-arms a second advisor.  The
    stopped marker is verdict provenance's second, independent source (the
    first is PreToolUse's token consumption): with it, one drifting hook cannot
    make every legitimate verdict read as forged.
    """
    event = read_event()
    ws = Workspace.from_env(event.get("session_id", ""))
    agent_type = str(event.get("agent_type") or event.get("subagent_type") or "")
    if agent_type not in ADVISOR_TYPES:
        sys.exit(0)
    ws.advisor_running_path.unlink(missing_ok=True)
    ws.advisor_stopped_path.touch()


def compact_note() -> None:
    """PreCompact hook: tell the summarizer of the loop memory, and mark a
    compaction the window is causing.  It never blocks.

    The harness runs it when it starts on a compaction's summary, the main
    conversation's and each subagent's (which carries its agent_id).  A summary
    prepared in the background starts while the agent still works, tens of
    thousands of tokens before it replaces the context, and no second event
    comes when it does (measured 2026-12, 2.1.334).  The stdout is the
    harness's channel into the summary: whatever no brief reached is asked to
    survive there.  The mark says the window is compacting this agent:
    post_tool_batch briefs it if it was not briefed yet, and close_cycle reads
    where the window compacted it.  This event has the last word on the mark,
    for every agent: the gauge leaves it ahead without knowing what compaction
    will come, or what kind of agent it marks.  Outside an armed loop the hook
    is silent, and the loop's own agents get no note.
    """
    event = read_event()
    ws = Workspace.from_env(event.get("session_id", ""))
    if not ws.active_path.exists():
        sys.exit(0)
    mark = ws.compacting_path(agent_key(event))
    try:
        if window_caused(event):
            mark.touch()
        else:
            mark.unlink(missing_ok=True)
    except OSError:
        pass
    if loop_agent(event):
        sys.exit(0)
    sys.stdout.write(format_summary_note(memory_of(ws, event)))


def post_tool_batch() -> None:
    """PostToolBatch hook: note that the main agent worked, and brief an agent
    of an armed loop whose compaction is near — once between two of its
    compactions.

    The main agent's tool batch stamps the marker the next stop reads to tell a
    working round from a bare one (worked_since_arm), and takes down the one that
    says an own-rest loop did nothing since it was asked.  A call to compact is
    due once the batch that made it is over, and taken back by the next one.

    Every tool batch of the main agent and of each subagent ends here, ahead of
    the agent's next request, so the brief rides additionalContext into the
    context that is about to be summarized.  It is due when the agent's mark
    stands — left by the gauge once the engine's own figures put the agent
    within the margin, or by compact_note when the window is already
    compacting it — or when its context has come within the margin of the size
    its model last compacted at (close_cycle): the measure where the gauge does
    not speak.  The runner ends this entry before python for a session with no
    armed loop.
    """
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
    if loop_agent(event):
        sys.exit(0)
    agent = agent_key(event)
    if ws.briefed_path(agent).exists():
        sys.exit(0)
    if not (ws.compacting_path(agent).exists() or near_compaction(ws, event)):
        sys.exit(0)
    if claim(ws.briefed_path(agent)):
        deliver_context("PostToolBatch", format_prepare_notice(memory_of(ws, event)))


def prepare_command() -> None:
    """UserPromptExpansion hook (matcher: ploop:prepare-compact): hand the
    preparation brief to the agent of a session a person is about to compact.

    The brief rides the turn as context, not as the skill body: an invoked
    skill's body is re-attached after every compaction, and this instruction
    must not outlive the compaction it prepares.  A session that never launched
    a loop has no loop memory, and the expansion is blocked.
    """
    event = read_event()
    if event.get("command_name", "") != "ploop:prepare-compact":
        sys.exit(0)
    ws = Workspace.from_env(event.get("session_id", ""))
    if not ws.unattended:
        block_expansion(NO_LOOP_TO_PREPARE)
    ws.adopt_memory()
    deliver_context("UserPromptExpansion", format_prepare_notice(main_memory(ws)))


def rebalance_command() -> None:
    """UserPromptExpansion hook (matcher: ploop:rebalance): open a rebalance.

    A person calls it when a long loop needs its course reviewed: the main
    agent gets the review's brief with the records to judge from, and — for
    this one turn — the authority to amend the anchor (amend_anchor).  Only a
    typed command expands, so the token this hook leaves is the person's act;
    the brief rides the turn as context because an invoked skill's body is
    re-attached after every compaction, and neither the review nor its
    authority may outlive the turn.  It answers a paused loop as well as an
    armed one, and blocks where there is no loop to review or the advisor has
    concluded it.
    """
    event = read_event()
    if event.get("command_name", "") != "ploop:rebalance":
        sys.exit(0)
    ws = Workspace.from_env(event.get("session_id", ""))
    if not ws.anchor_path.exists() or not ws.log_path.exists():
        block_expansion(NO_LOOP_TO_REBALANCE)
    if load_ledger(ws.ledger_path)["phase"] == CONVERGED:
        block_expansion(ANCHOR_CONCLUDED)
    ws.adopt_memory()
    ws.amend_token_path.touch()
    records = {"anchor": ws.anchor_path, "loop log": ws.log_path}
    if ws.advice_history_path.exists():
        records["audit history"] = ws.advice_history_path
    records["loop memory"] = main_memory(ws)
    deliver_context(
        "UserPromptExpansion",
        format_rebalance_brief(
            records=records,
            amend_command=own_command(ws, "amend-anchor"),
            focus=command_text(event),
        ),
    )


def amend_anchor() -> None:
    """amend-anchor --data-dir D --session S <file>: the anchor becomes the
    file's text.  The main agent runs it within a rebalance (rebalance_command
    names the call); it is no hook and reads no event.

    Refused — exit 1, the reason on stderr, nothing written — when no rebalance
    is open, when the text is blank, and when the kind its frontmatter declares
    is unreadable or differs from the launch's: that is not the rebalance's to
    change.  Otherwise the anchor file is rewritten, the loop
    log records the amendment and its provenance (the advisor reads the log as
    action-history, and the anchor file at every audit), the amended marker is
    set, and the rebalance's one amendment is spent.
    """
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
    elif loop_kind(text) != loop_kind(read_anchor(ws)):
        refusal = KIND_KEPT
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


def compact_at_rest() -> None:
    """compact-at-rest --data-dir D --session S: the main agent's answer that no
    matter is open and its context may go (decision 31).  The hold names the
    call; it is no hook and reads no event.

    It leaves the call and nothing else: hooks/gauge.ts, which alone can,
    compacts as the turn ends — if the call still stands by then.
    """
    parser = argparse.ArgumentParser(prog="ploop-hook compact-at-rest")
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--session", required=True)
    args = parser.parse_args()
    ws = Workspace(Path(args.data_dir), args.session)
    if not (ws.active_path.exists() and own_rest(read_anchor(ws))):
        sys.stderr.write(NO_REST_TO_COMPACT_IN + "\n")
        sys.exit(1)
    ws.compact_path.write_text(CALLED)
    sys.stdout.write(COMPACTION_CALLED)


def guard() -> None:
    """The unattended guard: PreToolUse (EnterPlanMode), PermissionRequest,
    Elicitation, and the stall Notifications — one gate, four answers.

    Outside a session that launched a loop it stays silent, so a human session
    sees every dialog as usual.  Inside one — subagents and workflow agents too,
    whose events carry the session's id — no dialog is left to a human: plan
    mode is refused before entry, a permission request is denied with a reason
    fitted to the tool, an elicitation is declined, and a wait the guard could
    not answer (the harness raised it outside these events) becomes a Stall
    entry in the loop log for docent and the advisor to read.
    """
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
    """UserPromptExpansion hook (matcher: ploop:launch): the whole launch prep.

    Fires when /ploop:launch <anchor> expands; the anchor is the command's
    text (command_text).

    Four guards block the expansion (block_expansion — pure, turn erased): an
    armed loop (active marker), because relaunching over it would overwrite the
    anchor and log mid-flight and orphan an in-flight advisor — /ploop:off
    pauses it first; a blank anchor, because the skill body would otherwise
    announce an activation this hook never armed (a ghost loop); a frontmatter
    the hook cannot read (frontmatter_fault), because that must not arm another
    loop for days; and any unmet Claude Code prerequisite (unmet_prerequisites),
    since a loop launched without them silently degrades or stalls — the notice
    lists each fix.

    A real launch clears the prior anchor's round state, makes the memory
    (whatever an earlier anchor of this session left there stays, the queue
    too), starts the round log with the anchor text (an anchor
    owns one log, and its final summary reads the anchor first; the finished
    log survives ordinary turns), writes the anchor, records the launch
    directory (the provenance docent scopes its listing by), arms the loop, and
    delivers into the launch turn the loop's kind, then the memory and queue
    addresses, then the text of a memory the anchor names.  The kind is the anchor's fact, which the static skill body
    cannot state truly for every kind (decision 26).  The skill body directs
    the agent at the memory and the queue, so the addresses ship with the
    directive: an address that arrived only at the first stop would leave the
    opening round to invent its own, and every mechanism keyed to the real
    queue (the advisor's conditional line, the drain directive) would then be reading an empty file while the queue filled
    elsewhere — a divergence with no signal (decision 21).
    """
    event = read_event()
    if event.get("command_name", "") != "ploop:launch":
        sys.exit(0)
    ws = Workspace.from_env(event.get("session_id", ""))
    if ws.active_path.exists():
        block_expansion(
            "An advisor loop is already active. Pause it with /ploop:off, then launch again."
        )
    anchor = command_text(event)
    if not anchor:
        block_expansion("The anchor is empty. Run it as /ploop:launch <anchor>.")
    if fault := frontmatter_fault(anchor):
        block_expansion(f"{fault} Fix the anchor and launch again.")
    if unmet := unmet_prerequisites(event):
        block_expansion(PREREQUISITE_HEADER + "\n\n" + "\n".join(unmet))
    ws.clear_round_state()
    ws.adopt_memory()
    ws.log_path.write_text(f"[[ ANCHOR ]]\n\n{anchor}\n\n")
    ws.anchor_path.write_text(anchor)
    ws.project_path.write_text(project_dir(event))
    ws.active_path.touch()
    memory = main_memory(ws)
    notice = format_launch_notice(anchor, memory, ws.candidates_path)
    text = format_memory_text(memory, CONTEXT_CAP - len(notice) - 2)
    deliver_context("UserPromptExpansion", f"{notice}\n\n{text}" if text else notice)


def off_command() -> None:
    """UserPromptExpansion hook (matcher: ploop:off): pause the loop on demand.

    off is the quiet pause half of the manual pause/resume pair (/ploop:on
    resumes).  Unlike auto-termination — the advisor's verdict or an anomaly
    failsafe, which END the loop and have the main agent recap the log, an
    exposed behavior this leaves untouched — off just drops the active gate so
    the next stop passes (exit 0) and no directive is presented, while the
    round state (ledger, audit-history, round_start_line) is preserved for
    /ploop:on to resume from.

    With no active loop (never launched, already off, or already ended) the
    expansion is blocked (block_expansion — pure, turn erased) so the skill body
    never announces a pause that didn't happen.  An active loop is paused: the
    active gate is dropped (the running marker too — the pause is unconditional,
    even with a background advisor in flight).  No end notice — the skill body
    carries the quiet, non-imperative notice; whether the main agent mentions it
    to the user is left to the main agent.
    """
    event = read_event()
    if event.get("command_name", "") != "ploop:off":
        sys.exit(0)
    ws = Workspace.from_env(event.get("session_id", ""))
    if not ws.active_path.exists():
        block_expansion("No active advisor loop to turn off.")
    ws.active_path.unlink(missing_ok=True)
    ws.advisor_running_path.unlink(missing_ok=True)


def on_command() -> None:
    """UserPromptExpansion hook (matcher: ploop:on): resume the loop.

    on is the universal wake/resume button.  It re-arms the loop so the next stop
    presents the round directive (exit 2), and it resumes the loop from ANY
    stalled state — paused by /ploop:off, ended by an anomaly failsafe, or stuck
    mid-round by an exception (an accidental ESC, an API error, a usage limit;
    these leave the loop active and touch no state) — so it wakes a
    long-running loop by hand, even one still marked active, ahead of the
    heartbeat that would.  The sole exception is a FINISHED anchor (done): the
    advisor certified completion, a genuine end rather than a stall, so on
    refuses it and the user launches a fresh anchor.

    A resume requires the on-disk anchor and log (else there is no loop to
    resume), refuses a converged anchor (phase == converged), and re-checks
    launch's prerequisites — the permission mode can change mid-session; any
    failure blocks the expansion (block_expansion — pure, turn erased) so the
    skill body never announces a resume that didn't happen, and the user gets a
    clear reason.

    The resume normalizes the round state to a clean arming point regardless of
    how the loop stalled: the stale handoff/gate transients (token, running
    marker, report, narration) are cleared so the first resumed stop arms cleanly,
    and the ledger's phase is reset to fresh (so the next stop skips judging a
    round whose token was never armed) with the anomaly streak cleared, while
    audit-history and round_start_line are preserved by the merge (the resumed
    round's slice covers everything since the stall).  The skill body confirms
    the resume.
    """
    event = read_event()
    if event.get("command_name", "") != "ploop:on":
        sys.exit(0)
    ws = Workspace.from_env(event.get("session_id", ""))
    if not ws.anchor_path.exists() or not ws.log_path.exists():
        block_expansion(
            "No advisor loop to resume. Launch one with /ploop:launch <anchor>."
        )
    ledger = load_ledger(ws.ledger_path)
    if ledger["phase"] == CONVERGED:
        block_expansion(ANCHOR_CONCLUDED)
    if unmet := unmet_prerequisites(event):
        block_expansion(PREREQUISITE_HEADER + "\n\n" + "\n".join(unmet))
    ws.advisor_token_path.unlink(missing_ok=True)
    ws.advisor_running_path.unlink(missing_ok=True)
    ws.advisor_stopped_path.unlink(missing_ok=True)
    ws.asked_path.unlink(missing_ok=True)
    ws.advice_path.unlink(missing_ok=True)
    ws.narration_path.unlink(missing_ok=True)
    save_ledger(ws.ledger_path, {**ledger, "phase": FRESH, "anomalies": 0})
    ws.active_path.touch()
