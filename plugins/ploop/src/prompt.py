"""Prompt — assemble the standing round directive and the loop notices.

Every stop of an armed loop injects one standing directive: narrate the finished
round (the narrator call, run by the main agent at depth 1), then judge the state
against the anchor — keep working, or convene the advisor when the mission reads
complete or an independent audit is wanted.  The advisor is the completion gate:
only its verdict certifies completion, and the directive spells both Agent calls
out verbatim so nothing is left for the LLM to construct.  An anchor that
declares its own end has no gate: its stops get the hold — the directive with
everything of the narrator and the advisor taken out (decision 26).

The advisor reads five sections in canonical order:

    role (advisor system prompt)
    -> anchor           (anchor file)
    -> action-history   (loop log, then the freshest narration)
    -> audit-history    (advice-history file — prior audit reports)
    -> instructions     (static prompt file)

action-history is the flight recorder: the hook slices each round's own lines out
of the main transcript into a small file (round_path) and the narrator — invoked
by the main agent every round, not by the advisor — renders it into the loop log.
The slice is a pure line range [round_start .. end-of-transcript-at-this-stop],
so the hook does no message-format parsing and the loop carries no dependency on
the transcript's internal message shapes.  Accumulated narrations keep the audit
input bounded no matter how long the mission runs.
"""

import textwrap
from datetime import datetime
from pathlib import Path

INSTRUCTION_PATH = Path(__file__).resolve().parent.parent / "prompts" / "instruction.md"

# The one string that ties deadline_status (producer) to format_directive
# (consumer): an expired status opens with this prefix, and the directive's
# mandatory-audit branch keys on it.  A reworded status that forgot the
# consumer would silently reopen the keep-working branch past the deadline.
DEADLINE_EXPIRED_PREFIX = "expired"

# The one value of the frontmatter `end:` and `rest:` keys: the anchor leaves that
# judgment to the loop (decisions 26, 30).
OWN = "own"


def self_audit(amended: bool) -> tuple[str, str]:
    """The anchor self-audit: the directive's step 2 and the hold's opening — one
    wording, so the two hand-backs of a stop never drift apart.  An amended
    anchor is called that: the launch command's text keeps coming back with the
    skill body, and the stop says which of the two is the anchor (decision 29)."""
    anchor = "amended anchor" if amended else "anchor"
    return (
        f"Re-read your {anchor} and hold your state against it.",
        "Work remains -> keep working now.",
    )


def split_frontmatter(anchor: str) -> tuple[dict[str, str], str]:
    """anchor → (최상단 frontmatter의 key → 값, 그 뒤의 본문).

    frontmatter는 anchor 첫 줄의 `---`로 열려 다음 `---` 줄로 닫히는 block이다 —
    닫히지 않은 block은 frontmatter가 아니고(전부 본문), 본문의 `key:`는 산문이다.
    같은 key는 첫 값이 이긴다.
    """
    lines = anchor.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, anchor
    close = next(
        (i for i, line in enumerate(lines[1:], 1) if line.strip() == "---"), None
    )
    if close is None:
        return {}, anchor
    keys: dict[str, str] = {}
    for line in lines[1:close]:
        key, sep, value = line.partition(":")
        if sep:
            keys.setdefault(key.strip(), value.strip())
    return keys, "\n".join(lines[close + 1 :])


def own_end(anchor: str) -> bool:
    """True iff the anchor declares its own end (frontmatter `end: own`): its
    loop holds every stop and runs no loop agent (decision 26)."""
    return split_frontmatter(anchor)[0].get("end") == OWN


def own_rest(anchor: str) -> bool:
    """True iff an own-end anchor also declares its own rest (`rest: own`): its
    loop is asked once after work and may then rest (decision 30)."""
    return own_end(anchor) and split_frontmatter(anchor)[0].get("rest") == OWN


def named_memory(anchor: str) -> str:
    """Where the anchor says its loop's memory lies (frontmatter `memory:`), as
    written — "" when it leaves that to ploop (decision 27)."""
    return split_frontmatter(anchor)[0].get("memory", "").strip("\"'")


def loop_kind(anchor: str) -> tuple[bool, bool]:
    """The kind of loop the anchor declares, comparable across amendments."""
    return own_end(anchor), own_rest(anchor)


def frontmatter_fault(anchor: str) -> str:
    """Why what the frontmatter declares cannot be read — "" when it can.  A
    declaration the hook cannot read must never arm another loop."""
    keys = split_frontmatter(anchor)[0]
    if keys.get("end", OWN) != OWN:
        return "The anchor's frontmatter `end:` must be `own`, or absent."
    if "rest" in keys and (keys["rest"] != OWN or "end" not in keys):
        return (
            "The anchor's frontmatter `rest:` must be `own` beside `end: own`, or"
            " absent."
        )
    if "memory" in keys and not named_memory(anchor):
        return "The anchor's frontmatter `memory:` must name a file or a directory."
    return ""


def deadline_status(anchor: str, now: datetime) -> str:
    """anchor frontmatter의 deadline을 now 기준 status로 렌더링 — 미선언이면 "".

    `deadline:` 값은 timezone 있는 ISO 8601이어야 읽힌다 — parse 불가나 timezone
    부재는 원문을 unreadable로 표면화한다(조용한 무장 해제는 거짓 안심이다).
    여기서는 시각 사실만 만든다 — 판단은 advisor 몫이고, expired가 directive의 소집
    의무화로 이어지는 것도 그 판단의 배달일 뿐이다(결정 20).
    """
    value = split_frontmatter(anchor)[0].get("deadline")
    if value is None:
        return ""
    try:
        deadline = datetime.fromisoformat(value)
    except ValueError:
        deadline = None
    if deadline is None or deadline.tzinfo is None:
        return f"unreadable: {value[:40]}"
    seconds = (deadline - now).total_seconds()
    hours, minutes = divmod(int(abs(seconds) // 60), 60)
    span = f"{hours}h {minutes}m" if hours else f"{minutes}m"
    if seconds >= 0:
        return f"{span} remaining"
    return f"{DEADLINE_EXPIRED_PREFIX} {span} ago"


def deadline_header(deadline: str) -> str:
    """The status line that opens a stop's hand-back — directive or hold — when
    the anchor declares a deadline."""
    return f"deadline: {deadline}\n\n" if deadline else ""


def format_memory_notice(memory_path: Path, candidates_path: Path) -> str:
    """The loop's two addresses, worded once: the memory, and the promotion queue
    inside it.  "Loop memory", never bare "memory": a session with the harness's
    auto memory on has another directory by that name in its system prompt
    (measured 2026-12, 2.1.334 — the agent had to tell the two apart).

    Every delivery shares these lines: launch hands them over in the turn that arms
    the loop, the re-anchoring restores them after a compaction, and every directive
    or hold re-delivers them at a stop.  One wording, so the main agent never has
    two addresses to reconcile.
    """
    return f"Your loop memory: {memory_path}\nYour candidates queue: {candidates_path}"


# The harness turns a hook's context over 10,000 characters into a path and a
# 2,000-character preview (hooks reference); it counts each hook's on its own,
# and in UTF-16 units, being JavaScript.
CONTEXT_CAP = 10_000


def utf16(text: str) -> bytes:
    return text.encode("utf-16-le", "surrogatepass")


def format_memory_text(memory_path: Path, room: int = CONTEXT_CAP) -> str:
    """The text of a memory the anchor names, laid before the main agent where its
    context holds none of it: at the launch, and after a compaction (decision
    27).  "" for a directory, which names no text of its own, and for a file not
    there yet.  What does not fit is said to be missing: a page that seems whole
    is not read again."""
    try:
        text = memory_path.read_text().strip()
    except OSError, UnicodeDecodeError:
        return ""
    if not text:
        return ""
    lead = f"Your loop memory as it stands, {memory_path}:\n\n"
    rest = "\n\n[It goes on: read the rest in the file.]"
    if len(utf16(lead + text)) > 2 * room:
        left = max(0, 2 * room - len(utf16(lead + rest)))
        text = utf16(text)[:left].decode("utf-16-le", "ignore") + rest
    return lead + text


def format_prepare_notice(memory_path: Path) -> str:
    """What an agent is told ahead of a compaction (decision 28) — by the skill a
    person runs before /compact, and by the hook that sees an automatic
    compaction coming.  One wording for both.  Worded as facts of the session: a
    hook's context that reads as an out-of-band command is taken for an
    injection (hooks reference).

    Two things outlive the context, the work environment and the memory, and
    only this context can still tell what in either is dead — the opening fact
    is the reason for both, so neither gets one of its own.  The environment is
    cleared first, so the memory describes what remains.  The wording names the
    state to reach — no kind of thing to clear, no way to clear it: those are
    the agent's.  What it clears is what its own work left, all its context can
    judge; a subagent is briefed beside the work of others."""
    return (
        "Compaction is near: a summary will soon replace this context, and what"
        " lives only here will be lost.\n"
        "First clear the work environment of what your work left there and no"
        " longer needs.\n"
        "Then bring the loop memory up to date with what you now know — correct"
        " what went stale, record what is missing, delete what no longer holds:"
        f" {memory_path}\n"
    )


def format_summary_note(memory_path: Path) -> str:
    """What the compaction's summarizer is told (decision 28): the harness takes
    a PreCompact hook's stdout as instructions for the summary.  Whatever the
    brief did not reach, the summary is asked to carry across — with the
    memory's address, which nothing else restores to a subagent."""
    return (
        f"This agent keeps a loop memory at {memory_path} — documents it relies on"
        " after this compaction. In the summary, name that path and list what this"
        " conversation established that the documents may not hold yet: decisions,"
        " findings, state, open threads.\n"
    )


def format_launch_notice(anchor: str, memory_path: Path, candidates_path: Path) -> str:
    """What the launch delivers in the turn that arms the loop: the loop's kind,
    then its addresses (decisions 21, 26, 27).  The kind is the anchor's fact, so
    no static skill body could state it truly for every kind.  A loop that may
    rest hears what its silence means here, before it can fall silent (decision
    30)."""
    if own_end(anchor):
        kind = "The loop is active. No stop ends it — your anchor says what does."
        if own_rest(anchor):
            kind += (
                "\nA turn you answer without a tool call rests the loop until"
                " something wakes you — only while a monitor or a scheduled wakeup"
                " is alive to do it."
            )
    else:
        kind = (
            "The advisor loop is active. The advisor judges mission completion —"
            " the loop ends only by its verdict.\n"
            "Every stop's directive carries the narrator and advisor calls. When to"
            " convene the advisor is your judgment: when you judge the mission"
            " complete, or when you want an independent audit."
        )
    return f"{kind}\n{format_memory_notice(memory_path, candidates_path)}"


def format_anchor_notice(
    anchor: str, memory_path: Path, candidates_path: Path, *, amended: bool = False
) -> str:
    """What re-enters the main context right after a compaction (mechanism 2):
    everything of the launch a compaction can drop — its own delivery first, then
    the anchor's full text.  The harness turns a hook context over 10,000
    characters into a path and a 2,000-character preview, so what leads must be
    what has to survive at any anchor length (decision 26).  The same compaction
    brings the launch skill's body back with the anchor as launched, so an
    amended anchor is introduced as its replacement (decision 29)."""
    lead = (
        "Your anchor, amended since launch — this text replaces the launch"
        " command's; stay anchored to it:"
        if amended
        else "Your anchor — stay anchored to it:"
    )
    return (
        f"{format_launch_notice(anchor, memory_path, candidates_path)}\n\n"
        f"{lead}\n\n{anchor}"
    )


def format_rebalance_brief(
    *, records: dict[str, Path], amend_command: str, focus: str = ""
) -> str:
    """What a rebalance hands the main agent (decision 29): a place to review
    from, one question to review by, the records, and what amending the anchor
    sets off.  It gives no method.  The question — the loop as a launch of
    today — is there because the agent that chose a course reviews it toward
    confirming it, and because it yields the test of an amendment."""
    listed = "\n".join(f"{name}: {path}" for name, path in records.items())
    brief = (
        "The user called a rebalance: the loop leaves its course to examine the"
        " course itself, with the authority to amend its anchor.\n\n"
        "Step far back — out of the current round, out of the current strategy —"
        " and see the whole: where the loop set out and what the launch took for"
        " granted, the path it actually walked and what it passed over or assumed"
        " without testing, where it stands, and how far things have moved since"
        " launch — in the situation and in what is known. The records are"
        " complete where your recollection is a summary:\n"
        f"{listed}\n\n"
        "Then hold the course open again: were this loop launched today by a"
        " user who knew all of that, what would they ask for, and how would you"
        " pursue it? The distance from there to the present course is what a"
        " rebalance closes. Look for the better course, not for reasons the"
        " present one is right, and reason it through to the end.\n\n"
        "Re-aim. Strategy lives in the loop memory: bring it in line with what"
        " the review settled. Amend the anchor where that user would have asked"
        " differently — toward what they are after, not toward what the loop has"
        " managed. An amendment re-judges whatever stood on the old text: trace"
        " what it sets off before you make it, and carry it through after. To"
        " amend, write the anchor's whole new text to a file — it replaces the"
        " old entire, and what it omits is no longer asked of the loop — and"
        " run\n"
        f"{amend_command} <file>\n"
        "It applies one amendment, within this rebalance; the frontmatter's"
        " `end:` stays as launched.\n\n"
        "Report to the user what holds, what changed, and why.\n"
    )
    return brief + (f"The user's focus: {focus}\n" if focus else "")


def format_hold(
    *,
    memory_path: Path,
    candidates_path: Path,
    deadline: str = "",
    amended: bool = False,
    may_rest: bool | None = None,
    full: str = "",
    compact_command: str = "",
) -> str:
    """An own-end loop's hand-back of a stop: the standing directive with
    everything of the narrator and the advisor taken out (decision 26).  It names
    no end — no stop ends this loop, so the anchor says what comes next: a run's
    last act, a purpose's next requirement.  A declared deadline opens it as
    information; with no advisor to enforce it, no branch closes on an expiry.
    The addresses close it, as they close the directive.  `may_rest` is set for an
    anchor that declares its own rest: whether something alive would wake the
    session — the rest is offered, or what it lacks is named (decision 30).  With
    the rest comes, once the context is `full` percent of the way to its
    compaction, the offer to have it now: what this context still holds alone the
    agent alone can tell, and too early loses more than too late (decision 31)."""
    lines = [
        *self_audit(amended),
        "Nothing remains -> do what your anchor says comes next.",
    ]
    if may_rest:
        lines.append(
            "Only waiting remains -> answer without a tool call: the loop rests"
            " until something wakes you."
        )
        if full:
            lines.append(
                f"This context is {full}% full. Only waiting remains, and all of it"
                " can be taken up again from the loop memory, a file or a record ->"
                " clear what your work left behind, bring the loop memory up to date,"
                f" then run as your last act:\n{compact_command}\nThe context is"
                " compacted as this turn ends, and what it takes does not come back."
            )
    elif may_rest is not None:
        lines.append(
            "Only waiting remains -> first set up what will wake you, a monitor or"
            " a scheduled wakeup: nothing alive would."
        )
    lines.append(format_memory_notice(memory_path, candidates_path))
    return deadline_header(deadline) + "\n".join(lines) + "\n"


def format_advice_history(advice_history: list[str]) -> str:
    """Format prior audit reports as <audit-N> blocks (audit-history).

    Each block is one audit verbatim, so the advisor sees its own prior findings
    and never re-flags an item the main agent already answered or rebutted.
    """
    if not advice_history:
        return "No prior audits."
    return "\n\n".join(
        f"<audit-{i + 1}>\n\n{advice}\n\n</audit-{i + 1}>"
        for i, advice in enumerate(advice_history)
    )


def format_directive(
    *,
    anchor_path: Path,
    round_path: Path,
    log_path: Path,
    advice_history_path: Path,
    advice_path: Path,
    narration_path: Path,
    memory_path: Path,
    candidates_path: Path,
    candidates_pending: bool,
    instruction_path: Path = INSTRUCTION_PATH,
    deadline: str = "",
    amended: bool = False,
) -> str:
    """Build the standing directive every armed stop injects.

    The directive spells both Agent calls out verbatim — the hook authors the
    exact invocations and the main agent relays them as written, the simplest and
    most deterministic path.  The narrator call is unconditional (the flight
    recorder), the advisor call is the main agent's judgment: convene it on a
    completion claim or whenever an independent audit is wanted.  Only the
    advisor certifies completion — the silent-exit failsafe is disclosed only
    after a first unanswered directive (the decline notice), never here.

    Both calls run in the background, as every subagent of an interactive
    session does (sub-agents: Claude cannot wait for one while fork mode is on,
    its default) — the stop that follows waits on them (decision 16) and their
    completion wakes the main agent.  The advisor Writes its report to
    advice_path — a clean file
    channel, since its chat message may carry reasoning prose — and reads the
    loop log plus the freshest narration as action-history, its own prior reports
    as audit-history.  A deadline surfaces to both participants from one status
    string: a header line for the main agent (convening is its decision, so the
    clock is its input too) and the same line inside the advisor prompt; an
    expired deadline closes the keep-working branch and makes convening the
    directive itself — judgment stays with the advisor.

    The addresses ride to the main agent on standing lines (launch delivers them
    first, the compaction re-anchoring restores them); the candidates queue also
    rides to the advisor, whose block names it only when
    candidates_pending — emptiness is decided here in code, so a loop that never
    queues candidates keeps its advisor prompt free of the promotion domain.
    """
    prefix = deadline_header(deadline)
    deadline_line = ""
    if deadline:
        deadline_line = f"\n                deadline: {deadline}"
    candidates_line = ""
    if candidates_pending:
        candidates_line = (
            f"\n                candidates: {candidates_path} — facts and terms"
            " the main agent queued for promotion; an un-promoted remainder is"
            " unfinished work"
        )
    narrator_call = textwrap.dedent(f"""\
        ```
        Agent(
            subagent_type="ploop:narrator",
            description="narrate action history",
            prompt='
                round: {round_path}
                narration-path: {narration_path}
            '
        )
        ```
    """)
    advisor_call = textwrap.dedent(f'''\
        ```
        Agent(
            subagent_type="ploop:advisor",
            description="audit the mission",
            prompt="""
                anchor: {anchor_path}{deadline_line}
                action-history: {log_path} then {narration_path}
                audit-history: {advice_history_path}{candidates_line}
                instructions: {instruction_path}
                report-path: {advice_path}
            """
        )
        ```
    ''')
    if deadline.startswith(DEADLINE_EXPIRED_PREFIX):
        judge = (
            "2. The deadline has expired. Run the advisor call below NOW —"
            " as soon as the narrator has returned — EXACTLY as written; it"
            " judges the wrap-up:\n\n"
        )
    else:
        judge = (
            "2. " + "\n   ".join(self_audit(amended)) + "\n\n"
            "3. ONLY when you judge the mission complete — or when you want an\n"
            "   independent audit — run the call below EXACTLY as written, once\n"
            "   the narrator has returned (the advisor reads its narration):\n\n"
        )
    body = (
        "1. Narrate the finished round — run the call below EXACTLY as written:\n\n"
        + narrator_call
        + "\n"
        + judge
        + advisor_call
        + "\n"
        + f"When the advisor returns, read its report at {advice_path}.\n"
        "Findings are observations, not orders: judge each against the anchor —\n"
        "act on what holds, rebut what does not (your rebuttal reaches the next\n"
        "audit). Only the advisor can certify completion.\n"
        f"{format_memory_notice(memory_path, candidates_path)}\n"
    )
    return prefix + body


def format_end_notice(
    cause: str,
    log_path: Path | None = None,
    candidates_path: Path | None = None,
) -> str:
    """Build the notice every termination path sends to the main agent.

    The main agent must clearly report the end and its cause to the user —
    whatever ended the loop.  The loop log is the one complete record (round
    narrations plus every audit), so the notice has the main agent recap it: over
    a long run the main agent's context may have auto-compacted early rounds
    away.  A candidates_path (passed when the queue still holds entries) appends
    the drain directive — promote or discard — so an automatic end never strands
    the queue.
    """
    notice = (
        f"The advisor loop has ended — {cause}. "
        f"Clearly report the end and its cause to the user."
    )
    if log_path is not None:
        notice += f" Read {log_path} and add a brief recap of the rounds."
    if candidates_path is not None:
        notice += (
            f" The candidates queue at {candidates_path} still holds entries — "
            "drain it before finishing: promote or discard each one."
        )
    return notice + "\n"
