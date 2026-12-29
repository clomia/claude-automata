"""Block `git commit` where the base is checked out or a transaction is parked.

protect.py holds the edits it can see; whatever else changes a file counts only once
committed. Detecting a commit is best effort. Once one is detected, a target that
cannot be resolved blocks, and a repository other than the session's passes."""

import json
import os
import re
import sys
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


def commit_targets(command: str) -> list[tuple[str | None, bool]]:
    """(-C path, whether a cd came before) for each commit found. A scan by tokens: no
    pattern a hostile string could stall."""
    found: list[tuple[str | None, bool]] = []
    cd_seen = False
    prepared = neutralize_heredocs(neutralize_quotes(command))
    for segment in re.split(r"[&|;\n]", prepared):
        tokens = segment.split()
        i = 0
        while i < len(tokens) and ENV_ASSIGN_RE.match(tokens[i]):
            i += 1
        if i >= len(tokens):
            continue
        head = tokens[i]
        if head in CD_HEADS:
            cd_seen = True
            continue
        if head != "git":
            continue
        i += 1
        c_path: str | None = None
        while i < len(tokens):
            token = tokens[i]
            if token in VALUE_OPTIONS:
                if token == "-C" and i + 1 < len(tokens):
                    c_path = tokens[i + 1].strip("\"'")
                i += 2
                continue
            if token.startswith("-"):
                i += 1
                continue
            if token == "commit":
                found.append((c_path, cd_seen))
            break
    return found


def resolve_dir(c_path: str | None, payload_cwd: str | None) -> str:
    return c_path or payload_cwd or os.environ.get("CLAUDE_PROJECT_DIR") or "."


def common_dir(directory: str | None = None) -> str | None:
    prefix = ("-C", directory) if directory else ()
    return git(*prefix, "rev-parse", "--path-format=absolute", "--git-common-dir")


UNRESOLVED_DENY = (
    "[base-commit-block] cannot resolve this commit's target repository before it "
    "runs (`cd` earlier in the command, or a `-C` path that does not exist yet) — "
    "fail-closed. Run the commit as its own command, or give `-C` a literal "
    "path that already exists."
)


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
    targets = commit_targets(command)
    if not targets:
        return

    base = base_branch()
    session_common = common_dir()
    if base is None or session_common is None:
        return

    for c_path, cd_before in targets:
        if c_path is None and cd_before:
            deny(UNRESOLVED_DENY)
        target = resolve_dir(c_path, payload_cwd)
        target_common = common_dir(target)
        if target_common is None:
            deny(UNRESOLVED_DENY)
        if target_common != session_common:
            continue
        branch = git("-C", target, "rev-parse", "--abbrev-ref", "HEAD")
        if branch is None or branch == base:
            deny(base_deny(base))
        if branch == "HEAD" and landed_place(base, target):
            deny(f"[base-commit-block] {landed_notice(base)}")
        if is_parked(branch, target):
            deny(f"[base-commit-block] {parked_notice(branch)}")


if __name__ == "__main__":
    main()
