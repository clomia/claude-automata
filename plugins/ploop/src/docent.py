"""Docent — finds the records of the loops launched in this project, for questions about
them.

It reads and never writes. Which loops exist is resolved at every query, since
sessions change on a relaunch. A loop of another directory is counted, never shown."""

import argparse
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

from src.prompt import named_memory, split_frontmatter
from src.state import CONVERGED, Workspace, load_ledger


def resolve_data_dir(flag: str | None) -> Path | None:
    for value in (flag, os.environ.get("CLAUDE_PLUGIN_DATA")):
        if value and value.strip():
            return Path(value.strip())
    found = sorted(claude_home().glob("plugins/data/ploop-*"))
    return found[0] if found else None


def claude_home() -> Path:
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


def resolve_project_dir(flag: str | None) -> str:
    for value in (flag, os.environ.get("CLAUDE_PROJECT_DIR")):
        if value and value.strip():
            return value.strip().rstrip("/") or "/"
    return str(Path.cwd())


def find_transcripts(session_id: str) -> list[Path]:
    return sorted(claude_home().glob(f"projects/*/{session_id}.jsonl"))


def launched_here(ws: Workspace, project_dir: str) -> bool:
    try:
        recorded = ws.project_path.read_text().strip()
    except OSError, UnicodeDecodeError:
        return False
    return recorded.rstrip("/") == project_dir.rstrip("/")


def last_activity(ws: Workspace) -> float:
    """The transcript counts too: the loop's own files only move at stops."""
    stamps = []
    for path in (
        ws.anchor_path,
        ws.log_path,
        ws.ledger_path,
        ws.round_path,
        ws.advice_history_path,
        *find_transcripts(ws.session_id),
    ):
        try:
            stamps.append(path.stat().st_mtime)
        except OSError:
            pass
    return max(stamps, default=0.0)


def iso(mtime: float) -> str:
    return datetime.fromtimestamp(mtime, tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def human_size(n: float) -> str:
    for unit in ("B", "KB", "MB"):
        if n < 1024:
            return f"{n:.0f}{unit}" if unit == "B" else f"{n:.1f}{unit}"
        n /= 1024
    return f"{n:.1f}GB"


def anchor_head(path: Path) -> str:
    try:
        for line in split_frontmatter(path.read_text())[1].splitlines():
            if line.strip():
                return line.strip()
    except OSError, UnicodeDecodeError:
        pass
    return "(unreadable)"


def describe(path: Path) -> str:
    try:
        size = path.stat().st_size
    except OSError:
        return f"{path} (absent)"
    return f"{path} (empty)" if size == 0 else f"{path} ({human_size(size)})"


def describe_dir(path: Path) -> str:
    try:
        count = sum(1 for entry in path.rglob("*") if entry.is_file())
    except OSError:
        return f"{path} (absent)"
    if not path.is_dir():
        return f"{path} (absent)"
    return f"{path} (empty)" if count == 0 else f"{path} ({count} files)"


def describe_memory(ws: Workspace) -> str:
    try:
        memory = ws.memory_at(named_memory(ws.anchor_path.read_text()))
    except OSError, UnicodeDecodeError:
        memory = ws.memory_path
    return describe(memory) if memory.is_file() else describe_dir(memory)


def render_session(ws: Workspace) -> str:
    ledger = load_ledger(ws.ledger_path)
    active = ws.active_path.exists()
    lines = [
        (
            f"session {ws.session_id}  [{'ACTIVE' if active else 'inactive'}]"
            f"  phase={ledger['phase']}  round={ledger['round']}"
            f"  audits={len(ledger['advice_history'])}"
            f"  round_start_line={ledger['round_start_line']}"
            f"  last_activity={iso(last_activity(ws))}"
        ),
        f"  anchor head:     {anchor_head(ws.anchor_path)}",
        f"  anchor:          {describe(ws.anchor_path)}",
        f"  loop log:        {describe(ws.log_path)}",
        f"  audit history:   {describe(ws.advice_history_path)}",
        f"  round slice:     {describe(ws.round_path)}",
        f"  ledger:          {describe(ws.ledger_path)}",
        f"  memory:          {describe_memory(ws)}",
        f"  candidates:      {describe(ws.candidates_path)}",
    ]
    transcripts = find_transcripts(ws.session_id)
    for t in transcripts:
        try:
            written = f" (last write {iso(t.stat().st_mtime)})"
        except OSError:
            written = ""
        lines.append(f"  transcript:      {t}{written}")
        subagents = t.parent / ws.session_id / "subagents"
        if subagents.is_dir():
            lines.append(f"  worker records:  {subagents}/agent-*.jsonl")
        else:
            lines.append(f"  worker records:  {subagents} (absent)")
    if not transcripts:
        lines.append(f"  transcript:      not found under {claude_home() / 'projects'}")
    return "\n".join(lines)


def render(data_dir: Path, project_dir: str, exclude_converged: bool = False) -> str:
    sessions = [
        Workspace(data_dir, anchor.name.removesuffix("_anchor.md"))
        for anchor in data_dir.glob("*_anchor.md")
    ]
    if not sessions:
        return f"No loops found in {data_dir}."
    launched = [ws for ws in sessions if launched_here(ws, project_dir)]
    shown = launched
    notes = []
    if len(launched) < len(sessions):
        notes.append(
            f"{len(sessions) - len(launched)} loop(s) hidden "
            "(not attributed to this project directory)."
        )
    if exclude_converged:
        shown = [
            ws for ws in launched if load_ledger(ws.ledger_path)["phase"] != CONVERGED
        ]
        if len(shown) < len(launched):
            notes.append(f"{len(launched) - len(shown)} converged loop(s) excluded.")
    if not shown:
        return "\n".join([f"No loops for this project ({project_dir}).", *notes])
    ordered = sorted(
        shown, key=lambda ws: (not ws.active_path.exists(), -last_activity(ws))
    )
    listing = "\n\n".join(render_session(ws) for ws in ordered)
    return "\n\n".join([listing, "\n".join(notes)]) if notes else listing


def resolve() -> None:
    parser = argparse.ArgumentParser(prog="docent")
    parser.add_argument("--data-dir", default=None)
    parser.add_argument("--project-dir", default=None)
    parser.add_argument("--exclude-converged", action="store_true")
    args = parser.parse_args()
    data_dir = resolve_data_dir(args.data_dir)
    if data_dir is None or not data_dir.is_dir():
        sys.stdout.write(
            "No ploop data dir found (CLAUDE_PLUGIN_DATA unset and no "
            "~/.claude/plugins/data/ploop-*).\n"
        )
        return
    sys.stdout.write(
        render(data_dir, resolve_project_dir(args.project_dir), args.exclude_converged)
        + "\n"
    )
