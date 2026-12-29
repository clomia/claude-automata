"""State — the per-session workspace layout and the round ledger.

Workspace is the single authority for where a session's files live: the loop
state and the loop's memory under CLAUDE_PLUGIN_DATA, plus the two agent
handoff channels (advice, narration) under the system temp dir.  A Write TOOL
call into the protected ~/.claude routes to the auto-permission-mode
classifier and can be silently blocked, so the handoff writers use unprotected
temp, where it is auto-approved.  The memory is the main agent's own and has to
outlast a reboot, which temp does not: it relies on the launch prerequisite —
a bypassPermissions session writes protected paths unasked (ARCHITECTURE.md,
decision 27).

The ledger ({advice_history, round_start_line, anomalies, phase, round}) is the
loop's persisted state; the hook owns it as single writer — advisor and narrator
only hand off text files.  Five fields, each one fact:

- advice_history: the audit record — one entry per advisor report (the log's
  Audit entries number by its length).
- round_start_line: the transcript line where the current round's work begins —
  a file offset, not a message-format field — so the narrator reads that round's
  slice directly instead of the hook reconstructing it.
- anomalies: consecutive anomaly count (an advisor run that wrote nothing, or a
  bare stop that left the directive unanswered), reset to 0 by an audit or a
  working stop; the cap ends the loop before it can stalemate.
- phase: the round-cycle position — "fresh" (just launched/resumed: no token was
  armed yet, so an absent token must not read as consumed), "advising" (rounds
  running), "converged" (the advisor certified the mission complete).
  Read/judge iff phase == "advising"; /ploop:on resumes any phase except
  "converged".
- round: the ordinal of the round in progress — rounds are the stop-to-stop time
  slices of the transcript, advanced at every arm (the log's Round entries
  number by it, one behind: a round's narration lands at the next stop).

load_ledger always returns every key, so callers index directly and update by
merge ({**ledger, "phase": ...}): an omitted key is preserved, never
re-defaulted — a resumable anomaly end can't clobber round_start_line.

An exceptional stall (an ESC, an API error, a usage limit) touches no state —
the loop just stays active.  A turn the API failed still arms the heartbeat
(StopFailure), so that stall ends by itself once the API answers; a turn a
person cut waits for them, and /ploop:on re-arms either.
"""

import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

# The round-cycle position (ledger `phase`).
FRESH = "fresh"  # just launched/resumed — the next stop arms without judging
ADVISING = "advising"  # rounds running — the next stop reads, judges, then arms
CONVERGED = "converged"  # the advisor certified completion — /ploop:on refuses

# A call to compact (Workspace.compact_path).
CALLED = "called"
DUE = "due"


@dataclass(frozen=True)
class Workspace:
    """Every per-session file path, in one place."""

    data_dir: Path
    session_id: str

    @classmethod
    def from_env(cls, session_id: str) -> Workspace:
        return cls(Path(os.environ["CLAUDE_PLUGIN_DATA"]), session_id)

    def path(self, name: str) -> Path:
        return self.data_dir / f"{self.session_id}_{name}"

    @property
    def anchor_path(self) -> Path:
        return self.path("anchor.md")

    @property
    def unattended(self) -> bool:
        """A session that ever launched a loop is unattended for the rest of its
        life — a pause or an end does not bring a human back.  The anchor is the
        fact: launch writes it and nothing deletes it."""
        return self.anchor_path.exists()

    @property
    def project_path(self) -> Path:
        """The loop's launch directory — docent lists a loop only where it was
        launched.  Written at launch, backfilled at stop, never round-cleared."""
        return self.path("project")

    @property
    def active_path(self) -> Path:
        return self.path("active")

    @property
    def ledger_path(self) -> Path:
        return self.path("loop.json")

    @property
    def round_path(self) -> Path:
        return self.path("round.jsonl")

    @property
    def advice_history_path(self) -> Path:
        return self.path("advice_history.md")

    @property
    def log_path(self) -> Path:
        return self.path("loop.log")

    @property
    def advisor_token_path(self) -> Path:
        return self.path("advisor_token")

    @property
    def advisor_running_path(self) -> Path:
        return self.path("advisor_running")

    @property
    def advisor_stopped_path(self) -> Path:
        """Second verdict-provenance source: SubagentStop touches it when an
        advisor finishes, so a verdict survives PreToolUse drift (the token
        being the first source); cleared at every arm."""
        return self.path("advisor_stopped")

    @property
    def tool_batch_path(self) -> Path:
        """Stamped at every tool batch of the main agent: a stop reads it to
        tell a working round from a bare one (decision 24)."""
        return self.path("tool_batch")

    @property
    def asked_path(self) -> Path:
        """Stands from the hold that asked an own-rest loop what remains until the
        main agent's next tool batch: a stop that finds it follows a turn in
        which nothing was done (decision 30)."""
        return self.path("asked")

    @property
    def turn_path(self) -> Path:
        """Stands from the main agent's first request after a stop to its next
        stop: a turn is under way, or was cut — left by hooks/gauge.ts, taken down
        by the stop.  A stop another hook held is followed by a request too.  Its
        absence says no more than that no request is known (decision 30)."""
        return self.path("turn")

    @property
    def full_path(self) -> Path:
        """Says how full the main agent's context is, in percent of where it will
        be compacted, while that is worth a quiet point (hooks/gauge.ts) — a
        compaction takes it down (decision 31)."""
        return self.path("full")

    @property
    def compact_path(self) -> Path:
        """The main agent's call to compact as its turn ends, CALLED until the
        tool batch that made it is over and DUE from then on.  Whatever shows the
        call out of date takes it down: a later tool batch, a stop at which the
        loop may not rest, the next turn (decision 31)."""
        return self.path("compact")

    @property
    def heartbeat_nonce_path(self) -> Path:
        return self.path("heartbeat_nonce")

    @property
    def advice_path(self) -> Path:
        return Path(tempfile.gettempdir()) / f"ploop_{self.session_id}_advice.md"

    @property
    def narration_path(self) -> Path:
        return Path(tempfile.gettempdir()) / f"ploop_{self.session_id}_narration.md"

    @property
    def memory_path(self) -> Path:
        """The memory ploop gives a loop: the directory where its agents keep what
        the loop must not lose to a compaction, in whatever form they choose.
        Made at launch; nothing here ever deletes it.  An anchor may name another
        place for the main agent's (memory_at)."""
        return self.path("memory")

    def memory_at(self, named: str) -> Path:
        """The main agent's memory: where the anchor names it — from the launch
        directory, unless absolute — else the directory above."""
        if not named:
            return self.memory_path
        try:
            launched_in = self.project_path.read_text().strip()
        except OSError:
            launched_in = ""
        return Path(launched_in, os.path.expanduser(named))

    @property
    def candidates_path(self) -> Path:
        """The promotion queue, whose emptiness the loop machinery reads."""
        return self.memory_path / "candidates.md"

    @property
    def legacy_candidates_path(self) -> Path:
        """Where the queue lived before the memory existed; read only to sweep a
        running loop's queue across (adopt_memory)."""
        return Path(tempfile.gettempdir()) / f"ploop_{self.session_id}_candidates.md"

    def adopt_memory(self) -> None:
        """Make the memory, and sweep a pre-memory loop's queue into it.  Launch
        calls it for a fresh loop; every stop of an active loop calls it, so the
        loops launched before the memory existed converge without losing an
        entry — a stop held back by the background gate says nothing, so the
        agent may keep writing to the old address until a later stop names the
        new one, and each stop sweeps again."""
        try:
            self.memory_path.mkdir(parents=True, exist_ok=True)
            legacy = self.legacy_candidates_path
            if legacy.exists():
                entries = legacy.read_bytes()
                with self.candidates_path.open("ab") as queue:
                    if queue.tell() and entries:
                        queue.write(b"\n")
                    queue.write(entries)
                legacy.unlink()
        except OSError:
            pass  # a hook never breaks the session; the next stop tries again

    @property
    def amend_token_path(self) -> Path:
        """Set while a rebalance the user called is open — the one time the
        anchor may be amended (decision 29)."""
        return self.path("amend_token")

    @property
    def amended_path(self) -> Path:
        """Set once the anchor was amended: what the launch command carried is
        no longer the anchor (decision 29)."""
        return self.path("amended")

    def briefed_path(self, agent: str) -> Path:
        """Set once `agent` ("main", or a subagent's id) was told to bring the
        loop memory up to date — one brief between two of its compactions
        (decision 28)."""
        return self.path(f"briefed_{agent}")

    def compacting_path(self, agent: str) -> Path:
        """Set when a compaction of `agent` is near or under way — by the gauge
        (hooks/gauge.ts) once the engine's figures put its context within the
        margin, by PreCompact when the harness starts on the summary — until
        the compaction lands (decision 28)."""
        return self.path(f"compacting_{agent}")

    @property
    def thresholds_path(self) -> Path:
        """The context size at which each model last compacted in this session
        because of the window — where its next compaction is expected
        (decision 28)."""
        return self.path("thresholds.json")

    def clear_cycles(self) -> None:
        """A fresh loop owes every agent its brief again."""
        for mark in ("briefed", "compacting"):
            for path in self.data_dir.glob(f"{self.session_id}_{mark}_*"):
                path.unlink(missing_ok=True)

    def clear_round_state(self) -> None:
        """Remove the per-round loop state (anchor.md and active marker kept).

        Only launch calls this.  The memory stays, its candidates queue too: what
        is queued is lost nowhere but by the main agent's hand.
        """
        for path in (
            self.ledger_path,
            self.round_path,
            self.advice_history_path,
            self.advisor_token_path,
            self.advisor_running_path,
            self.advisor_stopped_path,
            self.heartbeat_nonce_path,
            self.tool_batch_path,
            self.asked_path,
            self.full_path,
            self.compact_path,
            self.advice_path,
            self.narration_path,
            self.amend_token_path,
            self.amended_path,
        ):
            path.unlink(missing_ok=True)
        self.clear_cycles()


def load_ledger(ledger_file: Path) -> dict:
    """Load the ledger filled with defaults; defaults on any failure.

    Always returns every key, so callers index directly and update by merge
    ({**ledger, "phase": ...}) — an omitted key is preserved, not re-defaulted.
    """
    defaults = {
        "advice_history": [],
        "round_start_line": 1,
        "anomalies": 0,
        "phase": FRESH,
        "round": 0,
    }
    if not ledger_file.exists():
        return defaults
    try:
        loaded = json.loads(ledger_file.read_text())
    except json.JSONDecodeError, OSError:
        return defaults
    return {**defaults, **loaded} if isinstance(loaded, dict) else defaults


def save_ledger(ledger_file: Path, ledger: dict) -> None:
    """Persist the ledger dict as-is.

    Callers build the next ledger by merge ({**ledger, ...}), so preservation is
    the default and only the changed fields are named at each transition.
    """
    ledger_file.write_text(json.dumps(ledger))
