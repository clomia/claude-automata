"""Block `git commit` where the base is checked out or a transaction is parked.

protect.py holds the edits it can see; whatever else changes a file counts only once
committed. The command is read ahead of the shell that runs it: where that leaves the
commit's directory open, it passes, as one in another repository does."""

import json
import os
import re
import shlex
import sys
from pathlib import Path
from typing import NoReturn

from src.repo import (
    base_branch,
    git,
    is_parked,
    landed_notice,
    landed_place,
    parked_notice,
)

SEPARATORS = "&|;\n"
ENV_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
HEREDOC_RE = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
VALUE_OPTIONS = {
    "-C",
    "-c",
    "--git-dir",
    "--work-tree",
    "--namespace",
    "--exec-path",
    "--config-env",
}
CD_HEADS = {"cd", "pushd"}
WRITTEN_OUT = re.compile(r"[^$`*?\[]+")


def read_event() -> tuple[str | None, str | None]:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError, OSError:
        return None, None
    if not isinstance(payload, dict):
        return None, None
    tool_input = payload.get("tool_input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    cwd = payload.get("cwd")
    return (
        command if isinstance(command, str) else None,
        cwd if isinstance(cwd, str) else None,
    )


def neutralize_quotes(command: str) -> str:
    """Separators inside quotes split nothing. An unclosed quote runs to the end: fewer
    segments, never a bogus one."""
    chars = list(command)
    quote = None
    i = 0
    while i < len(chars):
        char = chars[i]
        if quote:
            if char == quote:
                quote = None
            elif char in SEPARATORS:
                chars[i] = " "
        elif char in ("'", '"'):
            quote = char
        elif char == "\\":
            i += 1
        i += 1
    return "".join(chars)


def neutralize_heredocs(command: str) -> str:
    """A document is not a command."""
    out = command
    pos = 0
    while match := HEREDOC_RE.search(out, pos):
        body_start = out.find("\n", match.end())
        if body_start == -1:
            break
        span_end = len(out)
        offset = body_start + 1
        for line in out[body_start + 1 :].split("\n"):
            if line.strip() == match.group(2):
                span_end = offset + len(line)
                break
            offset += len(line) + 1
        folded = "".join(
            " " if c in SEPARATORS else c for c in out[body_start:span_end]
        )
        out = out[:body_start] + folded + out[span_end:]
        pos = span_end
    return out


def moved(place: Path | None, path: str) -> Path | None:
    """None where the path is not written out, or leads on from a place unknown."""
    target = Path(os.path.expanduser(path))
    if not WRITTEN_OUT.fullmatch(path) or path == "-":
        return None
    return target if target.is_absolute() else place and place / target


def words(segment: str) -> list[str]:
    try:
        return shlex.split(segment)
    except ValueError:  # an unclosed quote
        return segment.split()


def commit_targets(command: str, cwd: str) -> list[Path]:
    """The directory of each commit found, where the command writes it out. A scan by
    tokens: no pattern a hostile string could stall."""
    found: list[Path] = []
    here: Path | None = Path(cwd)
    prepared = neutralize_heredocs(neutralize_quotes(command))
    for segment in re.split(r"[&|;\n]", prepared):
        tokens = words(segment)
        i = 0
        while i < len(tokens) and ENV_ASSIGN_RE.match(tokens[i]):
            i += 1
        if i >= len(tokens):
            continue
        head = tokens[i]
        if head in CD_HEADS:
            here = moved(here, tokens[i + 1] if tokens[i + 1 :] else "~")
            continue
        if head.startswith("("):
            here = None  # a subshell: where it ends is not read here
        if head != "git":
            continue
        i += 1
        target = here
        while i < len(tokens):
            token = tokens[i]
            if token in VALUE_OPTIONS:
                if token == "-C" and i + 1 < len(tokens):
                    target = moved(target, tokens[i + 1])
                i += 2
                continue
            if token.startswith("-"):
                i += 1
                continue
            if token == "commit" and target is not None:
                found.append(target)
            break
    return found


def common_dir(directory: str | None = None) -> str | None:
    prefix = ("-C", directory) if directory else ()
    return git(*prefix, "rev-parse", "--path-format=absolute", "--git-common-dir")


def base_deny(base: str) -> str:
    return (
        f"[base-commit-block] '{base}' is protected — commit inside a transaction "
        "(/tx:open). For a repository outside this one, use git -C <path>."
    )


def deny(reason: str) -> NoReturn:
    print(reason, file=sys.stderr)
    sys.exit(2)


def main() -> None:
    command, payload_cwd = read_event()
    if command is None:
        return
    cwd = payload_cwd or os.environ.get("CLAUDE_PROJECT_DIR") or "."
    targets = commit_targets(command, cwd)
    if not targets:
        return

    base = base_branch()
    session_common = common_dir()
    if base is None or session_common is None:
        return

    for target in map(str, targets):
        if common_dir(target) != session_common:
            continue
        branch = git("-C", target, "rev-parse", "--abbrev-ref", "HEAD")
        if branch is None or branch == base:
            deny(base_deny(base))
        if branch == "HEAD" and landed_place(base, target):
            deny(f"[base-commit-block] {landed_notice(base)}")
        if is_parked(branch, target):
            deny(f"[base-commit-block] {parked_notice(branch)}")
