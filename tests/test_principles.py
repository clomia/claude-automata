"""The page of `principles` reaches a session and every agent it hires whole, in what
the harness hands over uncut."""

import json
import subprocess
from pathlib import Path

PLUGINS = Path(__file__).resolve().parent.parent / "plugins"
PLUGIN = PLUGINS / "principles"
CONTEXT_CAP = 10_000  # UTF-16 units of one hook's context (Claude Code)


def test_the_page_reaches_the_session_and_its_agents_whole():
    page = "".join((PLUGIN / name).read_text() for name in ("design.md", "judgment.md"))
    assert len(page.encode("utf-16-le")) // 2 <= CONTEXT_CAP
    wired = json.loads((PLUGIN / "hooks/hooks.json").read_text())["hooks"]
    assert set(wired) == {"SessionStart", "SubagentStart"}
    for event, [group] in wired.items():
        [hook] = group["hooks"]
        command = hook["command"].replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN))
        done = subprocess.run(
            [command, *hook["args"]], capture_output=True, text=True, check=True
        )
        assert json.loads(done.stdout)["hookSpecificOutput"] == {
            "hookEventName": event,
            "additionalContext": page,
        }


def test_refine_judges_by_the_same_design_principles():
    """refine stands alone, so it carries a copy."""
    copy = PLUGINS / "refine/skills/code/principles.md"
    assert copy.read_text() == (PLUGIN / "design.md").read_text()
