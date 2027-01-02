"""Where a session's files live. The table in ARCHITECTURE.md says what each means."""

import os
from dataclasses import dataclass
from pathlib import Path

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
    def log_path(self) -> Path:
        return self.path("loop.log")

    @property
    def tool_batch_path(self) -> Path:
        return self.path("tool_batch")

    @property
    def asked_path(self) -> Path:
        """Stands from the hold that asked until the main agent's next tool batch."""
        return self.path("asked")

    @property
    def turn_path(self) -> Path:
        """Stands from the main agent's first request after a stop to its next stop, or
        to the API error that ended the turn. A stop that another hook held is followed
        by a request too."""
        return self.path("turn")

    @property
    def woken_path(self) -> Path:
        """A wake was sent while no turn was under way; the gauge takes the mark and
        sees to it that the turn begins."""
        return self.path("woken")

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

    def clear_marks(self) -> None:
        """Only launch calls this. The memory stays, its candidates queue too."""
        for path in (
            self.heartbeat_nonce_path,
            self.tool_batch_path,
            self.asked_path,
            self.woken_path,
            self.full_path,
            self.compact_path,
            self.amend_token_path,
            self.amended_path,
        ):
            path.unlink(missing_ok=True)
        self.clear_cycles()
