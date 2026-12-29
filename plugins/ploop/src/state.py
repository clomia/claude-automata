"""Where a session's files live, and the round ledger.

The table in ARCHITECTURE.md says what each file means. Advice and narration go
through the system temp dir: a Write into the protected ~/.claude can be blocked.

The ledger is the hook's alone. `load_ledger` returns every key and callers save by
merge ({**ledger, ...}), so a field no one names is kept."""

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
        """A pause or an end does not bring a person back: the anchor is written at the
        launch and never deleted."""
        return self.anchor_path.exists()

    @property
    def project_path(self) -> Path:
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
        return self.path("advisor_stopped")

    @property
    def tool_batch_path(self) -> Path:
        return self.path("tool_batch")

    @property
    def asked_path(self) -> Path:
        """Stands from the hold that asked until the main agent's next tool batch."""
        return self.path("asked")

    @property
    def turn_path(self) -> Path:
        """Stands from the main agent's first request after a stop to its next stop. A
        stop that another hook held is followed by a request too."""
        return self.path("turn")

    @property
    def full_path(self) -> Path:
        return self.path("full")

    @property
    def compact_path(self) -> Path:
        """The main agent's call to compact, CALLED until the tool batch that made it is
        over and DUE from then on."""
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
        return self.path("memory")

    def memory_at(self, named: str) -> Path:
        """Where the anchor names the memory — from the launch directory, unless
        absolute — else ploop's own directory."""
        return self.at(named) if named else self.memory_path

    def at(self, named: str) -> Path:
        """A path as an anchor writes it, from the launch directory."""
        try:
            launched_in = self.project_path.read_text().strip()
        except OSError:
            launched_in = ""
        return Path(launched_in, os.path.expanduser(named))

    @property
    def candidates_path(self) -> Path:
        return self.memory_path / "candidates.md"

    @property
    def amend_token_path(self) -> Path:
        return self.path("amend_token")

    @property
    def amended_path(self) -> Path:
        return self.path("amended")

    def briefed_path(self, agent: str) -> Path:
        """One brief between two compactions of `agent`."""
        return self.path(f"briefed_{agent}")

    def compacting_path(self, agent: str) -> Path:
        """A compaction of `agent` is near, or under way."""
        return self.path(f"compacting_{agent}")

    def clear_cycles(self) -> None:
        """A fresh loop owes every agent its brief again."""
        for mark in ("briefed", "compacting"):
            for path in self.data_dir.glob(f"{self.session_id}_{mark}_*"):
                path.unlink(missing_ok=True)

    def clear_round_state(self) -> None:
        """Only launch calls this. The memory stays, its candidates queue too."""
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
    ledger_file.write_text(json.dumps(ledger))
