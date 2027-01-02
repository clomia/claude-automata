"""A real Claude Code session on this commit. The last release is installed,
`claude-automata update` brings this one, and a loop arms, works, rests, is woken — after a
turn the API refused, too — and ends. Landing publishes, so a release is seen to work
here or not at all.

The model is a stand-in on localhost: this proves the machinery, never the wording."""

import argparse
import fcntl
import json
import os
import pty
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import termios
import threading
import time
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import ClassVar

REPO = Path(__file__).resolve().parents[1]
SLUG = "clomia/claude-automata"
# What `init` has written so far. A release that needs more stops every installation that
# has only been updated: whoever adds a line here decides that.
SETTINGS = {
    "autoCompactEnabled": True,
    "env": {"CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH": "5"},
}
PURPOSE = "---\ninbox: in\n---\n\nThe standing purpose.\nDO: touch worked\n"
MISSION = "A mission with an end.\nDO: touch reached\n"
REFUSAL = b'{"type": "error", "error": {"type": "rate_limit_error", "message": "no"}}'
# A subscription's limit, always the same one. Once it is known, Claude Code opens a turn
# for the first wake after it and holds back the rest.
LIMIT = {
    "x-should-retry": "false",
    "anthropic-ratelimit-unified-status": "rejected",
    "anthropic-ratelimit-unified-representative-claim": "five_hour",
    "anthropic-ratelimit-unified-reset": str(int(time.time()) + 7200),
}


class Model(BaseHTTPRequestHandler):
    """Runs what follows `DO:` in the newest message, ends the loop where it is told how,
    refuses a `REFUSE` as a limit does, and says `ok` to anything else."""

    heard: ClassVar[list[str]] = []

    def log_message(self, *_: object) -> None:
        pass

    def do_GET(self) -> None:
        self.answer("application/json", b"{}")

    def do_POST(self) -> None:
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])) or "{}")
        if "/v1/messages" not in self.path or "count_tokens" in self.path:
            return self.answer("application/json", b'{"input_tokens": 10}')
        content = body["messages"][-1]["content"]
        blocks = content if isinstance(content, list) else [{"text": content}]
        said = "\n".join(str(b.get("text") or b.get("content")) for b in blocks)
        command = None
        if any(tool.get("name") == "Bash" for tool in body.get("tools") or []):
            self.heard.append(said)
            asked = blocks[-1].get("type") != "tool_result"
            orders = r'DO: ([\w ]+)|(".*" end --.*)|(REFUSE)'
            if asked and (found := re.findall(orders, said)):
                if found[-1][2]:
                    return self.answer("application/json", REFUSAL, 429, LIMIT)
                command = found[-1][0] or found[-1][1]
        self.answer("text/event-stream", stream(body["model"], command))

    def answer(
        self, kind: str, data: bytes, status: int = 200, more: dict | None = None
    ) -> None:
        self.send_response(status)
        size = {"Content-Type": kind, "Content-Length": str(len(data))}
        for name, value in (size | (more or {})).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)


def stream(model: str, command: str | None) -> bytes:
    """One turn of the Messages API: a Bash call, or the word `ok`."""
    if command:
        block = {"type": "tool_use", "id": f"toolu_{time.time_ns()}", "name": "Bash"}
        block["input"] = {}
        call = {"command": command, "description": "work"}
        delta = {"type": "input_json_delta", "partial_json": json.dumps(call)}
    else:
        block = {"type": "text", "text": ""}
        delta = {"type": "text_delta", "text": "ok"}
    message = {
        "id": f"msg_{time.time_ns()}",
        "type": "message",
        "role": "assistant",
        "model": model,
        "content": [],
        "stop_reason": None,
        "stop_sequence": None,
        "usage": {"input_tokens": 100, "output_tokens": 1},
    }
    ended = {"stop_reason": "tool_use" if command else "end_turn"}
    events = [
        {"type": "message_start", "message": message},
        {"type": "content_block_start", "index": 0, "content_block": block},
        {"type": "content_block_delta", "index": 0, "delta": delta},
        {"type": "content_block_stop", "index": 0},
        {"type": "message_delta", "delta": ended, "usage": {"output_tokens": 5}},
        {"type": "message_stop"},
    ]
    return "".join(
        f"event: {event['type']}\ndata: {json.dumps(event)}\n\n" for event in events
    ).encode()


class Machine:
    """A home of its own: nothing of the machine underneath is read or written."""

    def __init__(self, root: Path, claude: Path, port: int):
        self.root, self.claude = root, claude
        self.project, self.config = root / "project", root / "config"
        self.origin = root / "origin.git"
        for directory in (self.project / ".claude", self.config, root / "home"):
            directory.mkdir(parents=True)
        (self.project / ".claude/settings.json").write_text(json.dumps(SETTINGS))
        (self.project / "anchor.md").write_text(PURPOSE)
        (self.project / "mission.md").write_text(MISSION)
        trusted = {
            "hasTrustDialogAccepted": True,
            "hasCompletedProjectOnboarding": True,
        }
        onboarded = {
            "hasCompletedOnboarding": True,
            "theme": "dark",
            "bypassPermissionsModeAccepted": True,
            "projects": {str(self.project): trusted},
        }
        (self.config / ".claude.json").write_text(json.dumps(onboarded))
        (self.config / "settings.json").write_text(
            json.dumps({"skipDangerousModePermissionPrompt": True})
        )
        (root / "gitconfig").write_text(
            f'[url "{self.origin}"]\n'
            f"\tinsteadOf = https://github.com/{SLUG}.git\n"
            f"\tinsteadOf = git@github.com:{SLUG}.git\n"
            "[user]\n\tname = t\n\temail = t@example.com\n"
        )
        self.env = {
            name: value
            for name, value in os.environ.items()
            if not name.startswith(("CLAUDE", "ANTHROPIC", "GIT_"))
        } | {
            "PATH": f"{claude.parent}{os.pathsep}{os.environ['PATH']}",
            "HOME": str(root / "home"),
            "GIT_CONFIG_GLOBAL": str(root / "gitconfig"),
            "CLAUDE_CONFIG_DIR": str(self.config),
            "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{port}",
            "CLAUDE_CODE_OAUTH_TOKEN": "nobody",
            "DISABLE_AUTOUPDATER": "1",
            "DISABLE_TELEMETRY": "1",
            "DISABLE_ERROR_REPORTING": "1",
            "TERM": "xterm-256color",
        }

    def run(self, *command: str | Path, cwd: Path | None = None) -> str:
        done = subprocess.run(
            [str(part) for part in command],
            cwd=cwd or self.project,
            env=self.env,
            capture_output=True,
            text=True,
            check=False,
        )
        if done.returncode:
            sys.exit(f"{' '.join(map(str, command))}\n{done.stdout}{done.stderr}")
        return done.stdout

    def publish(self, commit: str) -> None:
        """Without the rewriting of addresses: under it git takes this for a push to
        the repository's own origin, and moves its `origin/main`."""
        subprocess.run(
            ["git", "push", "-q", "-f", self.origin, f"{commit}:refs/heads/main"],
            cwd=REPO,
            env={**self.env, "GIT_CONFIG_GLOBAL": os.devnull},
            check=True,
        )

    def versions(self) -> dict[str, str]:
        rows = json.loads(self.run("claude", "plugin", "list", "--json"))
        kit = [row for row in rows if row["id"].endswith("@claude-automata")]
        assert not any(row.get("errors") for row in kit), kit
        return {row["id"].partition("@")[0]: row["version"] for row in kit}


class Session:
    """`claude` on a terminal, as a person or a program would open it."""

    def __init__(self, machine: Machine, *args: str):
        self.output = bytearray()
        self.pid, self.terminal = pty.fork()
        if self.pid == 0:
            os.chdir(machine.project)
            os.execve(machine.claude, [str(machine.claude), *args], machine.env)
        fcntl.ioctl(self.terminal, termios.TIOCSWINSZ, struct.pack("4H", 50, 160, 0, 0))
        threading.Thread(target=self.read, daemon=True).start()

    def read(self) -> None:
        try:
            while data := os.read(self.terminal, 65536):
                self.output += data
        except OSError:
            pass

    def type(self, text: str) -> None:
        os.write(self.terminal, text.encode())
        time.sleep(0.5)
        os.write(self.terminal, b"\r")

    def screen(self) -> str:
        text = self.output.decode(errors="replace")
        text = re.sub(
            r"\x1b(\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(\x07|\x1b\\)|.)", " ", text
        )
        return re.sub(r"\s{2,}", "\n", text)[-3000:]

    def close(self) -> None:
        os.kill(self.pid, 9)
        os.waitpid(self.pid, 0)


def prove(claude: Path, released: str) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 0), Model)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    root = Path(tempfile.mkdtemp(prefix="live-")).resolve()
    machine = Machine(root, claude, server.server_port)
    machine.run("git", "init", "-q", "--bare", "-b", "main", machine.origin)
    machine.run("git", "init", "-q")

    machine.publish(released)
    machine.run("claude", "plugin", "marketplace", "add", SLUG)
    for name in ("ploop", "tx", "refine"):
        plugin = f"{name}@claude-automata"
        machine.run("claude", "plugin", "install", plugin, "--scope", "user")
    before = machine.versions()
    machine.publish("HEAD")
    machine.run("uv", "run", "--project", REPO, "claude-automata", "update")
    after = machine.versions()
    here = {
        name: json.loads(
            (REPO / f"plugins/{name}/.claude-plugin/plugin.json").read_text()
        )["version"]
        for name in after
    }
    assert after == here, (before, after, here)
    for name in after:
        paths = (f"plugins/{name}", f":!plugins/{name}/tests")
        changed = machine.run(
            "git", "diff", "--name-only", released, "HEAD", "--", *paths, cwd=REPO
        )
        if changed and before[name] == after[name]:
            sys.exit(f"{name} changed and kept its version: no update would bring it")
    print(f"updated {before} -> {after}")

    permitted = ("--permission-mode", "bypassPermissions")
    session = Session(machine, *permitted, "/ploop:launch anchor.md")

    def step(name: str, seen: Callable[[], object], seconds: float = 25) -> None:
        began = time.monotonic()
        while not seen():
            if time.monotonic() - began > seconds:
                print("\n".join(line[-600:] for line in Model.heard[-3:]))
                sys.exit(f"NOT {name} within {seconds:.0f}s\n{session.screen()}")
            time.sleep(0.2)
        print(f"{name} after {time.monotonic() - began:.1f}s")

    def put(word: str) -> None:
        (machine.project / "in/.word").write_text(word)
        (machine.project / "in/.word").rename(machine.project / "in/word")

    def armed() -> list[Path]:
        return list(machine.config.glob("plugins/data/ploop*/*_active"))

    try:
        step("armed", armed)
        step(
            "anchored",
            lambda: any("The standing purpose" in said for said in Model.heard),
        )
        step("worked", (machine.project / "worked").exists)
        time.sleep(4)
        quiet = len(Model.heard)
        time.sleep(6)
        assert armed() and len(Model.heard) == quiet, "a loop at rest was disturbed"
        print("rested")
        put("a word from outside. DO: touch woken")
        step("woken", (machine.project / "woken").exists)
        time.sleep(5)
        assert len(Model.heard) == quiet + 2, "a wake that began its turn came twice"
        for refusal in ("the limit met", "the limit standing"):
            put(f"{refusal}: REFUSE")
            step(refusal, lambda said=refusal: said in Model.heard[-1])
            time.sleep(3)
        put("DO: touch recovered")
        step("woken past the limit", (machine.project / "recovered").exists)
        time.sleep(3)
        session.type("/ploop:off")
        step("paused by a person", lambda: not armed())
        session.type("/ploop:launch mission.md")
        step("reached", (machine.project / "reached").exists)
        step("ended by its agent", lambda: not armed())
    finally:
        session.close()
        server.shutdown()
    shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--claude", type=Path, default=shutil.which("claude"))
    parser.add_argument("--released", default="origin/main")
    args = parser.parse_args()
    prove(Path(args.claude).absolute(), args.released)
