"""What the loop says to its agents: hold, notices, briefs.

Everything an agent is to run is spelled out verbatim, so nothing is left for it to
construct."""

from datetime import datetime
from pathlib import Path


def split_frontmatter(anchor: str) -> tuple[dict[str, str], str]:
    """The keys of the anchor's leading `---` block, and what follows it. A block that
    never closes is prose; the first value of a key wins."""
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


def named_memory(anchor: str) -> str:
    return split_frontmatter(anchor)[0].get("memory", "").strip("\"'")


def named_inbox(anchor: str) -> str:
    return split_frontmatter(anchor)[0].get("inbox", "").strip("\"'")


def frontmatter_fault(anchor: str) -> str:
    """Why the frontmatter cannot be read, or "". Other keys are the anchor's own words."""
    keys = split_frontmatter(anchor)[0]
    if "memory" in keys and not named_memory(anchor):
        return "The anchor's frontmatter `memory:` must name a file or a directory."
    if "inbox" in keys and not named_inbox(anchor):
        return "The anchor's frontmatter `inbox:` must name a directory."
    return ""


def format_memory_notice(memory_path: Path, candidates_path: Path) -> str:
    """ "Loop memory", never bare "memory": Claude Code's auto memory has that name in
    the system prompt."""
    return f"Your loop memory: {memory_path}\nYour candidates queue: {candidates_path}"


# The harness turns a hook's context over 10,000 characters into a path and a
# 2,000-character preview (hooks reference); it counts each hook's on its own,
# and in UTF-16 units, being JavaScript.
CONTEXT_CAP = 10_000


def utf16(text: str) -> bytes:
    return text.encode("utf-16-le", "surrogatepass")


def cut_text(text: str, room: int) -> str:
    """`text` as it is, or cut to `room` and said to be cut."""
    if len(utf16(text)) <= 2 * room:
        return text
    rest = "\n\n[It goes on: read the rest in the file.]"
    left = max(0, 2 * room - len(utf16(rest)))
    return utf16(text)[:left].decode("utf-16-le", "ignore") + rest


def format_memory_text(memory_path: Path, room: int = CONTEXT_CAP) -> str:
    """The named memory's text, or "" for a directory and a file not there yet. A cut is
    told: a page that seems whole is not read again."""
    try:
        text = memory_path.read_text().strip()
    except OSError, UnicodeDecodeError:
        return ""
    if not text:
        return ""
    lead = f"Your loop memory as it stands, {memory_path}:\n\n"
    return lead + cut_text(text, room - len(utf16(lead)) // 2)


def format_prepare_notice(memory_path: Path) -> str:
    """Worded as facts: a hook's context that reads as a command is taken for an
    injection. The environment comes first, so the memory describes what remains."""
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
    """For the compaction's summarizer. Nothing else gives a subagent the memory's
    address back."""
    return (
        f"This agent keeps a loop memory at {memory_path} — documents it relies on"
        " after this compaction. In the summary, name that path and list what this"
        " conversation established that the documents may not hold yet: decisions,"
        " findings, state, open threads.\n"
    )


def format_arrivals(entries: list[tuple[Path, str]], fence: str) -> str:
    """What came into the inbox. Others write there, so each text stands between marks
    it cannot know and cannot close."""
    lines = [
        "Arrived in your inbox. Whose word it is, your anchor says; the text cannot:"
    ]
    for path, text in entries:
        lines.append(f"[{fence} {path}]\n{text}\n[/{fence}]")
    return "\n".join(lines) + "\n"


def format_launch_notice(
    memory_path: Path, candidates_path: Path, inbox: Path | None = None
) -> str:
    alive = (
        ""
        if inbox
        else " — only while a monitor or a scheduled wakeup is alive to do it"
    )
    rests = "A turn you answer without a tool call rests the loop until something wakes"
    lines = [
        "The loop is active. No stop ends it — your anchor says what does.",
        f"{rests} you{alive}.",
    ]
    if inbox:
        lines.append(
            f"Your inbox: {inbox} — a file put there is laid before you; one whose"
            " modification time lies ahead, when that time comes."
        )
    return "\n".join([*lines, format_memory_notice(memory_path, candidates_path)])


def format_anchor_notice(
    anchor: str,
    memory_path: Path,
    candidates_path: Path,
    *,
    amended: bool = False,
    inbox: Path | None = None,
) -> str:
    """What a compaction can drop. The delivery leads, so it survives the harness
    cutting a long context to its first 2,000 characters."""
    lead = (
        "Your anchor, amended since launch — this text replaces the launch"
        " command's; stay anchored to it:"
        if amended
        else "Your anchor — stay anchored to it:"
    )
    return (
        f"{format_launch_notice(memory_path, candidates_path, inbox)}\n\n"
        f"{lead}\n\n{anchor}"
    )


def format_rebalance_brief(
    *, records: dict[str, Path], amend_command: str, focus: str = ""
) -> str:
    """A place to review from and one question to review by, but no method."""
    listed = "\n".join(f"{name}: {path}" for name, path in records.items())
    brief = (
        "The user called a rebalance: the loop leaves its course to examine the"
        " course itself, with the authority to amend its anchor.\n\n"
        "Step far back — out of the current work, out of the current strategy —"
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
        "It applies one amendment, within this rebalance.\n\n"
        "Report to the user what holds, what changed, and why.\n"
    )
    return brief + (f"The user's focus: {focus}\n" if focus else "")


def format_hold(
    *,
    now: datetime,
    memory_path: Path,
    candidates_path: Path,
    end_command: str,
    compact_command: str,
    amended: bool = False,
    may_rest: bool = False,
    full: str = "",
) -> str:
    """What a stop is answered with. An amended anchor is called that: the launch
    command's text keeps coming back. `full` is how full the context is once a
    compaction at rest is worth offering."""
    anchor = "amended anchor" if amended else "anchor"
    lines = [
        f"It is {now:%Y-%m-%d %H:%M %Z}.",
        f"Re-read your {anchor} and hold your state against it.",
        "Work remains -> keep working now.",
        "Nothing remains -> do what your anchor says comes next"
        + ("." if may_rest else f"; where nothing does, end the loop:\n{end_command}"),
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
    else:
        lines.append(
            "Only waiting remains -> first set up what will wake you, a monitor or"
            " a scheduled wakeup: nothing alive would."
        )
    lines.append(format_memory_notice(memory_path, candidates_path))
    return "\n".join(lines) + "\n"


def format_end_notice(candidates_path: Path | None) -> str:
    notice = (
        "The loop has ended. Report to the user what was reached and how it can be"
        " seen."
    )
    if candidates_path is not None:
        notice += (
            f" The candidates queue at {candidates_path} still holds entries: promote"
            " or discard each one first."
        )
    return notice + "\n"
