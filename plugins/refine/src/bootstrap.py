"""Print the Workflow call of a refine run, filled in; the skill body runs this and
makes the call. A skill reaches a person and the model alike, where a prompt hook
would hear only the person. Diagnostics go to stderr."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent / "skills"
SKILLS = tuple(
    sorted(p.name for p in SKILLS_DIR.iterdir() if (p / "workflow.js").is_file())
)


def resolve_repomix() -> str:
    """Absolute, since the agents' shells may have another PATH."""
    if path := shutil.which("repomix"):
        return path
    if path := shutil.which("npx"):
        return f"{path} --yes repomix"
    if path := shutil.which("bunx"):
        return f"{path} repomix"
    return install_bun_bunx()


def install_bun_bunx() -> str:
    """Bun is one binary that installs without root."""
    print("no JS runtime found; installing bun to run repomix", file=sys.stderr)
    subprocess.run("curl -fsSL https://bun.sh/install | bash", shell=True, check=True)
    bunx = Path.home() / ".bun" / "bin" / "bunx"
    if not bunx.exists():
        raise RuntimeError("bun install did not produce bunx")
    return f"{bunx} repomix"


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] not in SKILLS:
        print(f"usage: bootstrap {{{'|'.join(SKILLS)}}} [focus ...]", file=sys.stderr)
        return 1
    skill = sys.argv[1]
    focus = " ".join(sys.argv[2:]).strip()
    project = Path(os.environ.get("CLAUDE_PROJECT_DIR") or ".").resolve()
    agora = Path(tempfile.mkdtemp(prefix=f"refine-{skill}-agora-"))

    skill_dir = SKILLS_DIR / skill
    script = str(skill_dir / "workflow.js")
    convention = skill_dir / "docs-surface.md"
    args = {
        "focusArea": focus,
        "projectDir": str(project),
        "agoraPath": str(agora),
        "repomixCmd": resolve_repomix(),
        "principlesPath": str(skill_dir / "principles.md"),
        "conventionPath": str(convention) if convention.exists() else "",
    }
    args_block = json.dumps(args, ensure_ascii=False, indent=2).replace("\n", "\n  ")
    print(
        f"Workflow({{\n  scriptPath: {json.dumps(script)},\n  args: {args_block}\n}})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
