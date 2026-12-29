"""A refine run has nobody at the terminal. Its Workflow call marks the session
unattended, for the session's life; from then on every dialog is refused, never
approved. The run starts only in bypassPermissions, by the event's effective mode."""

import json
import os
import sys
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parent.parent / "skills"

MODE_REFUSAL = (
    "refine runs unattended and starts only in bypassPermissions mode: start "
    "Claude Code with `claude --permission-mode bypassPermissions`, or Shift+Tab "
    "back to it if this session offers it (a repository's settings cannot grant "
    "this mode), then launch the workflow again."
)
# The guard's answers — ploop's guard gives the same, word for word
# (tests/test_unattended_contract.py).
QUESTION_DENIAL = (
    "Unattended run: nobody is here to answer. Decide yourself, state the "
    "assumption you made, and continue."
)
PLAN_MODE_DENIAL = (
    "Unattended run: leaving plan mode needs a human's approval, which never "
    "comes. Plan in your own reasoning and act."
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


def marker(event: dict) -> Path:
    session = str(event.get("session_id", ""))
    return Path(os.environ["CLAUDE_PLUGIN_DATA"]) / f"{session}_unattended"


def answer(hook_event: str, **fields: object) -> None:
    sys.stdout.write(
        json.dumps({"hookSpecificOutput": {"hookEventName": hook_event, **fields}})
    )


def inside(path: object) -> bool:
    return (
        isinstance(path, str)
        and bool(path)
        and WORKFLOWS in Path(path).resolve().parents
    )


def own_run(tool_input: dict) -> bool:
    """By the material it names, so an inline or resumed call is known too."""
    args = tool_input.get("args")
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except json.JSONDecodeError:
            args = None
    principles = args.get("principlesPath") if isinstance(args, dict) else None
    return inside(tool_input.get("scriptPath")) or inside(principles)


def arm() -> None:
    event = read_event()
    tool_input = event.get("tool_input") or {}
    if not isinstance(tool_input, dict) or not own_run(tool_input):
        sys.exit(0)
    if event.get("permission_mode") != "bypassPermissions":
        answer(
            "PreToolUse",
            permissionDecision="deny",
            permissionDecisionReason=MODE_REFUSAL,
        )
        sys.exit(0)
    path = marker(event)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch()


def guard() -> None:
    event = read_event()
    if not marker(event).exists():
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
