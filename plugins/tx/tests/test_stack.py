"""Park and land against a real clone with a real bare origin, and GitHub
played by a small in-memory stand-in that applies the CI gate the plugin
documents (references/ci-gate.md): the gated check runs for a pull request that
is not a draft, not labelled light, and alone or on top of its stack."""

import io
import itertools
import json
import os
import re
import shutil
import sys

import pytest
from conftest import run

from src import commit_guard, open_tx, protect, stack
from src.memory_check import MARK
from src.repo import is_parked, rebase_cmd
from src.seed import WORKFLOW_TARGET, workflow_source


class GitHub:
    def __init__(self, origin):
        self.origin = origin
        self.pulls = {}  # number -> {head, base, title, draft, labels, state}
        self.stacks = []  # ordered pull request numbers
        self.calls = []
        self.gated_runs = []
        self.gated_outcome = "pass"
        self.squash_title = "COMMIT_OR_PR_TITLE"  # GitHub's default
        self.admin = True
        self.refused = ()  # reads the token has no permission for
        self.broken = ()  # reads that fail for any other reason
        self.awaiting_approval = False  # a run held for one, completed on paper
        self.app_first = 0  # polls of a new head that show an App's check alone
        self.landed_as = {}

    def gate(self, number):
        pull = self.pulls[number]
        members = next((s for s in self.stacks if number in s), [number])
        return (
            not pull["draft"]
            and "tx-light" not in pull["labels"]
            and members[-1] == number
        )

    def rollup(self, number):
        """Every check run on the head: the run from the opening — the gated job
        skipped, as for any draft — and, once ready, the run that event starts."""
        pull = self.pulls[number]

        def check(name, verdict, run):
            """A check run as the rollup shows it (sampled 2026-12): unfinished,
            it has no conclusion; `lagging` is the finished job GitHub still
            reports as in progress."""
            conclusions = {
                "pass": "SUCCESS",
                "lagging": "SUCCESS",
                "skipping": "SKIPPED",
                "fail": "FAILURE",
                "pending": "",
            }
            return {
                "__typename": "CheckRun",
                "name": name,
                "workflowName": "ci",
                "status": (
                    "IN_PROGRESS" if verdict in ("pending", "lagging") else "COMPLETED"
                ),
                "conclusion": conclusions.get(verdict, "CANCELLED"),
                "detailsUrl": f"https://github.com/o/r/actions/runs/{run}/job/7",
            }

        shown = run(self.origin, "rev-parse", f"refs/heads/{pull['head']}")
        polls = pull.setdefault("polls", {})
        state = (shown, pull["draft"])
        polls[state] = polls.get(state, 0) + 1
        if polls[state] <= self.app_first:
            verdict = "pending" if polls[state] == 1 else "pass"
            app = {**check("scanner", verdict, 0), "workflowName": ""}
            return [{**app, "detailsUrl": "https://app.example"}]
        if pull["draft"] and not pull.get("opening"):
            pull["opening"] = "pass"  # the run of the opening shows up a poll later
            return []
        opening = 10 * number
        rows = [
            check("memory", pull.get("opening") or "pass", opening),
            check("gated", "skipping", opening),
        ]
        if not pull["draft"]:
            rows.append(check("memory", pull.get("memory", "pass"), opening + 1))
            rows.append(check("gated", pull.get("gated", "skipping"), opening + 1))
        if "app_run" in pull:
            app_run = check("scanner", pull["app_run"], 0)
            rows.append(
                {**app_run, "workflowName": "", "detailsUrl": "https://app.example"}
            )
        if "app" in pull:
            rows.append(
                {"__typename": "StatusContext", "context": "app", "state": pull["app"]}
            )
        return rows

    def narrow(self, asked, head):
        """The runs and the statuses of a head, as REST shows them (sampled
        2026-12): a run concludes with its last job, skipped if all were."""
        rows = [
            row
            for number, pull in self.pulls.items()
            if run(self.origin, "rev-parse", f"refs/heads/{pull['head']}") == head
            for row in self.rollup(number)
        ]
        if asked == "statuses":
            return {
                "statuses": [
                    {"context": row["context"], "state": row["state"].lower()}
                    for row in rows
                    if row["__typename"] == "StatusContext"
                ]
            }
        jobs = {}
        for row in rows:
            if "/actions/runs/" in row.get("detailsUrl", ""):
                url = row["detailsUrl"].partition("/job/")[0]
                jobs.setdefault(url, set()).add(row["conclusion"].lower())
        return {
            "workflow_runs": [
                {
                    "name": "ci",
                    "workflow_id": 5,
                    "html_url": url,
                    "conclusion": None
                    if "" in held
                    else next(iter(held - {"success", "skipped"}), None)
                    or ("success" if "success" in held else "skipped"),
                }
                for url, held in jobs.items()
            ]
            + [
                {
                    "name": "outside",
                    "workflow_id": 6,
                    "html_url": "https://github.com/o/r/actions/runs/1",
                    "conclusion": "action_required",
                }
            ]
            * self.awaiting_approval
        }

    def run_gh(self, args, payload=None):
        self.calls.append(" ".join(args[:3]))
        if args[:2] == ["repo", "view"]:
            return "o/r\n", ""
        if args[:2] == ["pr", "view"]:
            number = int(args[2])
            ref = f"refs/heads/{self.pulls[number]['head']}"
            shown = self.pulls[number].get("shown_head") or run(
                self.origin, "rev-parse", ref
            )
            rows = self.rollup(number)
            if "checks" in self.refused and rows:
                return None, (
                    "GraphQL: Resource not accessible by personal access token"
                    " (repository.pullRequest.statusCheckRollup.nodes.0)"
                )
            return json.dumps({"headRefOid": shown, "statusCheckRollup": rows}), ""
        if args[:2] == ["pr", "list"]:
            head = args[args.index("--head") + 1]
            found = [
                {
                    "number": n,
                    "title": p["title"],
                    "isDraft": p["draft"],
                    "labels": [{"name": name} for name in p["labels"]],
                    "body": p["body"],
                }
                for n, p in self.pulls.items()
                if p["head"] == head and p["state"] == "open"
            ]
            return json.dumps(found), ""
        if args[:2] == ["pr", "create"]:
            option = lambda name: args[args.index(name) + 1]
            assert "--draft" in args, "every pull request is born a draft"
            for earlier in self.pulls.values():
                earlier.setdefault("opening", "pass")  # time has passed for them
            number = len(self.pulls) + 1
            self.pulls[number] = {
                "head": option("--head"),
                "base": option("--base"),
                "title": option("--title"),
                "draft": True,
                "body": payload,
                "labels": [],
                "state": "open",
            }
            return f"https://example/pull/{number}\n", ""
        if args[:2] == ["pr", "edit"]:
            pull = self.pulls[int(args[2])]
            if "--title" in args:
                pull["title"] = args[args.index("--title") + 1]
            if "--body-file" in args:
                pull["body"] = payload
            if "--add-label" in args:
                pull["labels"].append(args[args.index("--add-label") + 1])
            if "--remove-label" in args:
                pull["labels"].remove(args[args.index("--remove-label") + 1])
            return "", ""
        if args[:2] == ["label", "create"]:
            return "", ""
        if args[:2] == ["pr", "ready"]:
            number = int(args[2])
            self.pulls[number]["draft"] = "--undo" in args
            if "--undo" in args:
                return "", ""
            if not self.pulls[number].get("opening") and self.gate(number):
                self.gated_runs.append(number)  # the opening's run, created too late
            if self.gate(number):
                self.gated_runs.append(number)
                self.pulls[number]["gated"] = self.gated_outcome
            return "", ""
        if args[0] == "api":
            path = args[1]
            if match := re.fullmatch(
                r"repos/o/r/(actions/runs\?head_sha=|commits/)(\w+)\S+", path
            ):
                asked = "runs" if match.group(1).startswith("actions") else "statuses"
                if asked in self.refused:
                    return None, (
                        "gh: Resource not accessible by personal access token (HTTP 403)"
                    )
                if asked in self.broken:
                    return None, "error connecting to api.github.com"
                return json.dumps(self.narrow(asked, match.group(2))), ""
            if path == "repos/o/r" and "PATCH" in args:
                if not self.admin:
                    return None, "HTTP 403"
                self.squash_title = args[-1].split("=")[1]
                return "{}", ""
            if path == "repos/o/r":
                return self.squash_title + "\n", ""
            if match := re.fullmatch(r"repos/o/r/stacks\?pull_request=(\d+)", path):
                held = [s for s in self.stacks if int(match.group(1)) in s]
                shaped = [
                    {
                        "number": 100 + self.stacks.index(s),
                        "pull_requests": [{"number": n} for n in s],
                    }
                    for s in held
                ]
                return json.dumps(shaped), ""
            if path == "repos/o/r/stacks":
                numbers = json.loads(payload)["pull_requests"]
                for below, above in itertools.pairwise(numbers):
                    assert self.pulls[above]["base"] == self.pulls[below]["head"]
                self.stacks.append(numbers)
                return "{}", ""
            if match := re.fullmatch(r"repos/o/r/stacks/(\d+)/add", path):
                members = self.stacks[int(match.group(1)) - 100]
                added = json.loads(payload)["pull_requests"]
                assert self.pulls[added[0]]["base"] == self.pulls[members[-1]]["head"]
                members.extend(added)
                return "{}", ""
            if match := re.fullmatch(r"repos/o/r/pulls/(\d+)/merge-async", path):
                top = int(match.group(1))
                members = next((s for s in self.stacks if top in s), [top])
                if any(self.pulls[n]["draft"] for n in members):
                    return None, "pull request is a draft"
                given = json.loads(payload).get("commit_title")
                for number in members:
                    assert MARK not in self.pulls[number]["body"]  # the squash has it
                    self.pulls[number]["state"] = "merged"
                    named = self.squash_title == "PR_TITLE"
                    title = f"{self.pulls[number]['title']} (#{number})"
                    self.landed_as[number] = given or (
                        title if named else "its commit's headline"
                    )
                run(
                    self.origin,
                    "update-ref",
                    "refs/heads/main",
                    f"refs/heads/{self.pulls[top]['head']}",
                )
                return json.dumps({"status": "merged", "details": {"sha": "x"}}), ""
        raise AssertionError(f"unexpected gh call: {args}")

    def merged(self):
        return [n for n, p in self.pulls.items() if p["state"] == "merged"]


@pytest.fixture
def world(gitrepo, tmp_path, monkeypatch):
    origin = tmp_path / "origin.git"
    run(gitrepo, "clone", "-q", "--bare", ".", str(origin))
    run(gitrepo, "remote", "add", "origin", str(origin))
    run(gitrepo, "fetch", "-q", "origin")
    github = GitHub(origin)
    monkeypatch.setattr(stack, "run_gh", github.run_gh)
    clock = [0.0]
    monkeypatch.setattr(stack.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(
        stack.time, "sleep", lambda seconds: clock.__setitem__(0, clock[0] + seconds)
    )
    return gitrepo, github


def entry(monkeypatch, capsys, function, *argv):
    """Run a tx-hook entry; (exit code, stdout, stderr)."""
    monkeypatch.setattr(sys, "argv", [function.__name__, *argv])
    try:
        function()
        code = 0
    except SystemExit as exit_:
        code = exit_.code or 0
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def work(repo, monkeypatch, capsys, name):
    """Open a transaction — on the base, or on the parked one checked out —
    and commit one file in it."""
    assert entry(monkeypatch, capsys, open_tx.main, name)[0] == 0
    (repo / f"{name}.txt").write_text(name)
    run(repo, "add", "-A")
    run(repo, "commit", "-q", "-m", f"feat(x): {name}")


def move_base(repo):
    """Put one commit on origin's base that the clone has not fetched."""
    moved = run(repo, "commit-tree", "-p", "main", "-m", "moved", "main^{tree}")
    run(repo, "push", "-q", "origin", f"{moved}:refs/heads/main")
    run(repo, "update-ref", "refs/remotes/origin/main", "main")
    return moved


def close(monkeypatch, capsys, function, name, *flags):
    return entry(
        monkeypatch,
        capsys,
        function,
        f"feat/x/{name}",
        "--title",
        f"feat(x): {name}",
        *flags,
    )


def test_a_lone_transaction_lands_through_a_draft(world, monkeypatch, capsys):
    """Born a draft, marked ready, checked, merged — and no trace left: the
    remote branch and the local one are gone, the base holds the work."""
    repo, github = world
    work(repo, monkeypatch, capsys, "a")
    code, out, _ = close(monkeypatch, capsys, stack.land, "a")
    assert (code, out) == (0, "landed #1\n")
    assert github.gated_runs == [1] and github.merged() == [1] and not github.stacks
    assert run(repo, "rev-parse", "--abbrev-ref", "HEAD") == "main"
    assert (repo / "a.txt").exists()
    assert run(repo, "branch", "--list", "tx-a") == ""
    assert run(github.origin, "branch", "--list", "feat/x/a") == ""


def test_a_linked_worktree_lands_without_touching_the_one_on_the_base(
    world, tmp_path, monkeypatch, capsys
):
    """Another worktree has the base checked out: the landing ends detached on
    the merged base, says so, and the next transaction — here a parked one with
    another on top — opens and lands from there.  The other worktree keeps its
    commit and its files."""
    repo, github = world
    linked = tmp_path / "linked"
    run(repo, "worktree", "add", "-q", "--detach", str(linked), "origin/main")
    monkeypatch.chdir(linked)
    held = run(repo, "rev-parse", "main")

    work(linked, monkeypatch, capsys, "a")
    code, out, _ = close(monkeypatch, capsys, stack.land, "a")
    assert code == 0 and out.startswith("landed #1\n")
    assert "stands detached on origin/main" in out
    work(linked, monkeypatch, capsys, "b")
    close(monkeypatch, capsys, stack.park, "b")
    work(linked, monkeypatch, capsys, "c")
    assert close(monkeypatch, capsys, stack.land, "c")[0] == 0

    assert github.merged() == [1, 2, 3]
    assert run(linked, "rev-parse", "--abbrev-ref", "HEAD") == "HEAD"
    assert run(linked, "rev-parse", "HEAD") == run(github.origin, "rev-parse", "main")
    assert all((linked / f"{name}.txt").exists() for name in "abc")
    assert run(repo, "branch", "--list", "tx-*") == ""
    assert run(repo, "rev-parse", "--abbrev-ref", "HEAD") == "main"
    assert run(repo, "rev-parse", "HEAD") == held and not (repo / "a.txt").exists()


def test_the_worktree_on_the_base_follows_where_the_repository_asks(
    world, tmp_path, monkeypatch, capsys
):
    """It comes along to the merged base with the files it is at work on, and one
    that cannot come is left as it is and named."""
    repo, github = world
    linked = tmp_path / "linked"
    run(repo, "worktree", "add", "-q", "--detach", str(linked), "origin/main")
    run(repo, "config", "tx.baseFollows", "true")
    monkeypatch.chdir(linked)

    (repo / "notes.txt").write_text("mine")
    work(linked, monkeypatch, capsys, "a")
    code, out, _ = close(monkeypatch, capsys, stack.land, "a")
    assert code == 0 and "did not follow" not in out
    assert run(repo, "rev-parse", "HEAD") == run(github.origin, "rev-parse", "main")
    assert (repo / "a.txt").exists() and (repo / "notes.txt").read_text() == "mine"

    (repo / "b.txt").write_text("in the way")
    work(linked, monkeypatch, capsys, "b")
    code, out, _ = close(monkeypatch, capsys, stack.land, "b")
    assert code == 0 and "did not follow" in out and github.merged() == [1, 2]
    assert (repo / "b.txt").read_text() == "in the way"


def test_the_guards_hold_the_place_a_landing_leaves(
    world, tmp_path, monkeypatch, capsys
):
    """Detached on the merged base, the checkout is closed as the base is: edits
    of tracked files and commits are refused, each naming the way out — until a
    transaction opens from it.  A checkout somebody detached for a look
    at something is no landing's, at the same commit too, and stays free."""
    repo, _github = world
    linked = tmp_path / "linked"
    run(repo, "worktree", "add", "-q", "--detach", str(linked), "origin/main")
    monkeypatch.chdir(linked)

    def guards():
        payload = {
            "tool_input": {
                "file_path": str(linked / "tracked.txt"),
                "command": "git commit -m x",
            },
            "cwd": str(linked),
        }
        refused = []
        for guard in (protect.main, commit_guard.main):
            monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
            code, _, err = entry(monkeypatch, capsys, guard)
            refused.append(code == 2 and "/tx:open" in err)
        return refused

    free = [False, False]
    assert guards() == free  # detached by hand
    work(linked, monkeypatch, capsys, "a")
    assert close(monkeypatch, capsys, stack.land, "a")[0] == 0
    assert guards() == [True, True]
    for place in ("HEAD~1", "origin/main"):  # somebody looks around, and is back
        run(linked, "switch", "-q", "--detach", place)
        assert guards() == free
    work(linked, monkeypatch, capsys, "b")
    assert guards() == free


def test_a_squash_commit_carries_the_transactions_title(world, monkeypatch, capsys):
    """GitHub names a one-commit pull request's squash by the commit's headline
    unless told otherwise: a lone landing says the title in the request, a stack
    needs the repository setting — and is refused where it cannot be set."""
    repo, github = world
    work(repo, monkeypatch, capsys, "a")
    assert close(monkeypatch, capsys, stack.land, "a")[0] == 0
    assert github.landed_as == {1: "feat(x): a (#1)"}
    assert github.squash_title == "COMMIT_OR_PR_TITLE"

    work(repo, monkeypatch, capsys, "b")
    close(monkeypatch, capsys, stack.park, "b")
    work(repo, monkeypatch, capsys, "c")
    github.admin = False
    code, _, err = close(monkeypatch, capsys, stack.land, "c")
    assert code == 1 and "squash commit title" in err and github.merged() == [1]
    github.admin = True
    assert entry(monkeypatch, capsys, stack.land)[0] == 0
    assert github.landed_as[2] == "feat(x): b (#2)"
    assert github.landed_as[3] == "feat(x): c (#3)"


def test_nothing_is_published_that_the_memory_check_would_refuse(
    world, tmp_path, monkeypatch, capsys
):
    """Where the repository has the workflow, its two checks are made before the push,
    and the pull request says so in the words the workflow skips by. Without npx only
    GitHub can make them, and nothing is claimed."""
    repo, github = world
    tools = tmp_path / "bin"
    tools.mkdir()
    npx = tools / "npx"
    npx.write_text(
        '#!/bin/sh\necho "✓ spec/a"; echo "✗ spec/b" >&2; exec test -e sound\n'
    )
    npx.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tools}{os.pathsep}{os.environ['PATH']}")
    workflow = repo / WORKFLOW_TARGET
    workflow.parent.mkdir(parents=True)
    workflow.write_text(workflow_source().read_text())
    (repo / "openspec").mkdir()
    (repo / "openspec/config.yaml").touch()
    (repo / "note.md").write_text("see `/tmp/x`\n")
    run(repo, "add", "-A")
    run(repo, "commit", "-q", "-m", "seeded")
    run(repo, "push", "-q", "origin", "main")

    def closes(function, name):
        code, _, err = close(monkeypatch, capsys, function, name)
        return code, err

    def amend(path, text):
        (repo / path).write_text(text)
        run(repo, "add", "-A")
        run(repo, "commit", "-q", "--amend", "--no-edit")

    work(repo, monkeypatch, capsys, "a")
    code, err = closes(stack.park, "a")
    assert code == 1 and "note.md: references /tmp/ path" in err
    amend("note.md", "clean\n")
    code, err = closes(stack.park, "a")
    assert code == 1 and "✗ spec/b" in err and "✓" not in err
    assert github.pulls == {} and "feat/x/a" not in run(github.origin, "branch")
    amend("sound", "")
    assert closes(stack.park, "a")[0] == 0
    said = re.findall(r"body, '(.+?)'\)", workflow.read_text())
    assert len(said) == 2 and all(words in github.pulls[1]["body"] for words in said)

    npx.write_text("#!/bin/sh\n")
    github.pulls[1]["body"] = f"why\n\n{MARK}"
    run(repo, "config", "--unset", "branch.tx-a.txparked")
    assert closes(stack.land, "a")[0] == 0 and github.pulls[1]["body"] == "why"

    work(repo, monkeypatch, capsys, "b")
    npx.unlink()
    (tools / "git").symlink_to(shutil.which("git"))
    monkeypatch.setenv("PATH", str(tools))
    assert closes(stack.park, "b")[0] == 0 and github.pulls[2]["body"] == ""


def test_a_branch_nobody_opened_as_a_transaction_lands_too(world, monkeypatch, capsys):
    repo, github = world
    assert close(monkeypatch, capsys, stack.land, "a")[0] == 1  # from the base itself
    run(repo, "switch", "-q", "-c", "by-hand")
    run(repo, "commit", "-q", "--allow-empty", "-m", "work")
    assert close(monkeypatch, capsys, stack.land, "a")[0] == 0
    assert github.merged() == [1] and "by-hand" not in run(repo, "branch")


def test_a_branch_pushed_under_its_own_name_goes_with_the_landing(
    world, monkeypatch, capsys
):
    """Also when it was amended since; one that holds another's commit stays."""
    repo, github = world

    def on_remote():
        return run(
            github.origin, "branch", "--list", "tx-*", "--format=%(refname:short)"
        )

    work(repo, monkeypatch, capsys, "a")
    run(repo, "push", "-q", "origin", "tx-a")
    run(repo, "commit", "-q", "--amend", "-m", "feat(x): said better")
    assert close(monkeypatch, capsys, stack.land, "a")[:2] == (0, "landed #1\n")
    assert on_remote() == ""

    work(repo, monkeypatch, capsys, "b")
    theirs = run(repo, "commit-tree", "-p", "tx-b", "-m", "theirs", "tx-b^{tree}")
    run(repo, "push", "-q", "origin", f"{theirs}:refs/heads/tx-b")
    code, out, _ = close(monkeypatch, capsys, stack.land, "b")
    assert code == 0 and "origin/tx-b stays" in out
    assert on_remote() == "tx-b"


def test_parked_transactions_stack_and_land_together(world, monkeypatch, capsys):
    """Each parked transaction is a draft based on the one below; the next opens
    on top of it.  Landing links them into one stack, marks them ready, runs
    the gated check once — on the top — and merges them all."""
    repo, github = world
    work(repo, monkeypatch, capsys, "a")
    assert close(monkeypatch, capsys, stack.park, "a")[1] == "parked tx-a: #1 (draft)\n"
    assert is_parked("tx-a") and close(monkeypatch, capsys, stack.park, "a")[0] == 1
    work(repo, monkeypatch, capsys, "b")
    assert close(monkeypatch, capsys, stack.park, "b", "--light")[1] == (
        "parked tx-b: #2 (draft) on #1\n"
    )
    work(repo, monkeypatch, capsys, "c")
    assert github.gated_runs == [] and all(p["draft"] for p in github.pulls.values())
    run(repo, "switch", "-q", "tx-b")
    under = entry(monkeypatch, capsys, stack.land)
    assert under[0] == 1 and "from the top" in under[2] and github.merged() == []
    run(repo, "switch", "-q", "tx-c")

    code, out, _ = close(monkeypatch, capsys, stack.land, "c")
    assert (code, out) == (0, "landed #1 #2 #3\n")
    assert github.stacks == [[1, 2, 3]]
    assert [p["base"] for p in github.pulls.values()] == [
        "main",
        "feat/x/a",
        "feat/x/b",
    ]
    assert github.gated_runs == [3] and github.merged() == [1, 2, 3]
    assert run(repo, "rev-parse", "--abbrev-ref", "HEAD") == "main"
    assert run(repo, "branch", "--list", "tx-*") == ""
    assert all((repo / f"{name}.txt").exists() for name in "abc")


def test_a_landing_that_ended_waiting_parks_as_a_draft(world, monkeypatch, capsys):
    repo, github = world
    work(repo, monkeypatch, capsys, "a")
    github.gated_outcome = "pending"
    assert close(monkeypatch, capsys, stack.land, "a")[0] == 3
    assert not github.pulls[1]["draft"]
    assert close(monkeypatch, capsys, stack.park, "a")[1] == "parked tx-a: #1 (draft)\n"
    assert github.pulls[1]["draft"]


def test_an_apps_early_check_does_not_speak_for_the_runs_still_to_come(
    world, monkeypatch, capsys
):
    """Seen 2026-12: the App's check came first and passed while no workflow run was
    listed yet, and the landing took that for a green head — after the mark of ready
    and after the push of a fix alike."""
    repo, github = world
    work(repo, monkeypatch, capsys, "a")
    github.app_first, github.gated_outcome = 3, "fail"
    for _ in range(2):
        code, _, err = close(monkeypatch, capsys, stack.land, "a")
        assert code == 1 and "failing checks: gated" in err and github.merged() == []
        run(repo, "commit", "-q", "--amend", "-m", "feat(x): a fix that is none")
    github.pulls[1]["gated"] = "pass"
    assert close(monkeypatch, capsys, stack.land, "a")[0] == 0


@pytest.mark.parametrize(
    ("below", "top", "gated"),
    [(True, True, []), (False, True, [2]), (True, False, [2])],
)
def test_the_top_is_light_only_when_the_whole_stack_is(
    world, monkeypatch, capsys, below, top, gated
):
    """The gate runs on the top alone, so the top speaks for every transaction
    under it: one that is not light brings the gated check back."""
    repo, github = world
    work(repo, monkeypatch, capsys, "a")
    close(monkeypatch, capsys, stack.park, "a", *(["--light"] if below else []))
    work(repo, monkeypatch, capsys, "b")
    code, _, _ = close(
        monkeypatch, capsys, stack.land, "b", *(["--light"] if top else [])
    )
    assert code == 0 and github.gated_runs == gated and github.merged() == [1, 2]


def test_landing_waits_for_the_checks_and_refuses_a_failure(world, monkeypatch, capsys):
    """Checks still running leave everything in place for the next call —
    which opens no second pull request; a failed check is refused.  A check
    that carries its conclusion is decided, whatever its status still reads."""
    repo, github = world
    work(repo, monkeypatch, capsys, "a")
    github.gated_outcome = "pending"
    began = stack.time.monotonic()
    code, _, err = close(monkeypatch, capsys, stack.land, "a", "--wait", "90")
    assert code == 3 and "run land again" in err and github.merged() == []
    assert 90 * 60 <= stack.time.monotonic() - began < 92 * 60
    assert run(repo, "rev-parse", "--abbrev-ref", "HEAD") == "tx-a"

    github.pulls[1]["gated"] = "fail"
    code, _, err = entry(monkeypatch, capsys, stack.land)
    assert code == 1 and "gated" in err and github.merged() == []

    github.pulls[1]["gated"] = "lagging"
    github.pulls[1]["app"] = "PENDING"
    assert entry(monkeypatch, capsys, stack.land)[0] == 3
    github.pulls[1]["app"] = "SUCCESS"
    assert entry(monkeypatch, capsys, stack.land)[1] == "landed #1\n"
    assert len(github.pulls) == 1 and github.gated_runs == [1]


def test_the_newest_run_of_a_workflow_is_the_one_that_counts(
    world, monkeypatch, capsys
):
    """A head holds the run from its opening and the run from being marked
    ready.  The job skipped in the first does not stand for the one that failed
    in the second, and a first run that was cancelled does not fail a second
    that passed.  After a fix is pushed, what GitHub still reports for the head
    before it is no verdict."""
    repo, github = world
    work(repo, monkeypatch, capsys, "a")
    github.gated_outcome = "fail"
    code, _, err = close(monkeypatch, capsys, stack.land, "a")
    assert code == 1 and "gated" in err and github.merged() == []

    (repo / "a.txt").write_text("fixed")
    run(repo, "commit", "-q", "-am", "fix(x): a")
    github.pulls[1]["shown_head"] = "the head before the push"
    assert entry(monkeypatch, capsys, stack.land)[0] == 3

    github.pulls[1]["shown_head"] = None
    github.pulls[1]["gated"] = "pass"
    github.pulls[1]["opening"] = "cancel"
    assert entry(monkeypatch, capsys, stack.land)[1] == "landed #1\n"


def test_a_token_refused_check_runs_lands_by_what_it_can_read(
    world, monkeypatch, capsys
):
    """GitHub grants a fine-grained token no check runs, and one of them fails
    the whole rollup: the runs and the statuses then decide, and the landing
    says what it did not see.  Half of them is no verdict, and a token refused
    those too is told so at once.  A token that reads check runs is held to
    all of them."""
    repo, github = world
    work(repo, monkeypatch, capsys, "a")
    github.gated_outcome = "fail"
    github.refused = ("checks",)
    code, _, err = close(monkeypatch, capsys, stack.land, "a")
    assert code == 1 and "#1 has failing checks: ci" in err

    pull = github.pulls[1]
    pull.update(gated="pending", app="SUCCESS", app_run="fail")
    assert entry(monkeypatch, capsys, stack.land)[0] == 3
    pull.update(gated="pass", app="PENDING")
    assert entry(monkeypatch, capsys, stack.land)[0] == 3
    pull["app"], github.awaiting_approval = "SUCCESS", True
    assert entry(monkeypatch, capsys, stack.land)[0] == 3
    pull["app"], github.awaiting_approval = "PENDING", False
    github.broken = ("statuses",)
    assert entry(monkeypatch, capsys, stack.land)[0] == 3

    github.refused = ("checks", "statuses")
    began = stack.time.monotonic()
    code, _, err = entry(monkeypatch, capsys, stack.land)
    assert code == 1 and "read access to Actions and Commit statuses" in err
    assert stack.time.monotonic() == began and github.merged() == []

    pull["app"], github.broken, github.refused = "SUCCESS", (), ()
    code, _, err = entry(monkeypatch, capsys, stack.land)
    assert code == 1 and "scanner" in err and github.merged() == []

    github.refused = ("checks",)
    code, out, _ = entry(monkeypatch, capsys, stack.land)
    assert code == 0 and out.startswith("landed #1\n") and "App's check runs" in out
    assert run(github.origin, "branch", "--list", "feat/x/a") == ""


def test_every_member_of_a_stack_is_judged(world, monkeypatch, capsys):
    """What a parked transaction's own pull request reports is no part of the
    top's checks: a failure under the top refuses the landing too."""
    repo, github = world
    work(repo, monkeypatch, capsys, "a")
    close(monkeypatch, capsys, stack.park, "a")
    work(repo, monkeypatch, capsys, "b")
    github.pulls[1]["memory"] = "fail"
    code, _, err = close(monkeypatch, capsys, stack.land, "b")
    assert code == 1 and "#1" in err and "memory" in err and github.merged() == []
    github.pulls[1]["memory"] = "pending"
    assert entry(monkeypatch, capsys, stack.land)[0] == 3
    github.pulls[1]["memory"] = "pass"
    assert entry(monkeypatch, capsys, stack.land)[1] == "landed #1 #2\n"


def test_closing_needs_a_synced_clean_transaction(world, monkeypatch, capsys):
    """Nothing is published from the base, from a dirty tree, or from a branch
    the base has moved past — the scan that gates a close postdates the rebase."""
    repo, github = world
    assert close(monkeypatch, capsys, stack.land, "a")[0] == 1
    work(repo, monkeypatch, capsys, "a")
    (repo / "a.txt").write_text("more")
    assert "not clean" in close(monkeypatch, capsys, stack.land, "a")[2]
    run(repo, "checkout", "-q", "a.txt")

    move_base(repo)
    code, _, err = close(monkeypatch, capsys, stack.land, "a")
    assert code == 1 and rebase_cmd("main") in err and github.pulls == {}


def test_the_sync_remedy_moves_the_whole_stack(world, monkeypatch, capsys):
    """One rebase from the top carries the parked transactions under it."""
    repo, _github = world
    work(repo, monkeypatch, capsys, "a")
    close(monkeypatch, capsys, stack.park, "a")
    work(repo, monkeypatch, capsys, "b")
    moved = move_base(repo)
    for command in rebase_cmd("main").split(" && "):
        run(repo, *command.split()[1:])
    assert run(repo, "merge-base", "tx-a", "origin/main") == moved
    assert run(repo, "rev-parse", "tx-b~1") == run(repo, "rev-parse", "tx-a")
