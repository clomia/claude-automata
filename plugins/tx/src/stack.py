"""Park and land. Transactions parked under one another are a GitHub stack; they land in
one request, and the checks a repository gates run once, on the top.

A pull request is born a draft and marked ready only when its stack and labels are in
place: the event of its opening carries neither. Both commands can be run again.
`land` exits 3 while checks still run."""

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import NoReturn

from src.memory_check import MARK, memory_check
from src.repo import (
    base_ahead_count,
    branch_note,
    current_branch,
    fetch,
    fetch_base,
    git,
    is_parked,
    note_branch,
    rebase_cmd,
    resolve_base_or_exit,
)
from src.seed import run_gh

LIGHT_LABEL = "tx-light"
LIGHT_DESCRIPTION = "tx: the gated checks add nothing to this change"
# A run GitHub starts for a pull request shows up among its checks a few
# seconds after the event (observed 2-5 s, 2026-12).  A draft just opened is
# given this long for the run of its opening to appear before it is marked
# ready; that mark and a push are followed by this wait too, for the run they
# start.  Only a workflow's run ends it: an App's check can come, and pass,
# before GitHub has listed the first run.
CHECKS_SETTLE_SECONDS = 30
# One `land` waits this long on running checks, the wait above included, before
# it hands the wait back (exit 3); with the merge's own wait it stays inside
# the ten minutes a foreground command gets.
CHECKS_WAIT_MINUTES = 7
MERGE_WAIT_SECONDS = 120
PASSING = ("SUCCESS", "SKIPPED", "NEUTRAL")
RUN_RE = re.compile(r"/actions/runs/(\d+)")
PENDING = 3
# GitHub's words, over GraphQL and REST, for a token without the permission.
REFUSED = "Resource not accessible"


def refuse(reason: str, code: int = 1) -> NoReturn:
    print(reason, file=sys.stderr)
    raise SystemExit(code)


def gh(*args: str, payload: str | None = None) -> str:
    out, reason = run_gh(list(args), payload)
    if out is None:
        refuse(f"gh {args[0]} {args[1] if len(args) > 1 else ''}: {reason}")
    return out


def chain(branch: str) -> list[str]:
    """Bottom first."""
    out = [branch]
    while parent := branch_note(out[0], "parent"):
        if git("rev-parse", "--verify", "--quiet", f"refs/heads/{parent}") is None:
            break
        out.insert(0, parent)
    return out


def opened_on(branch: str) -> list[str]:
    pattern = r"^branch\..*\.txparent$"
    out = git("config", "--get-regexp", pattern, f"^{re.escape(branch)}$") or ""
    return [
        line.split()[0][len("branch.") : -len(".txparent")] for line in out.splitlines()
    ]


def publish(branch: str, remote: str) -> bool:
    """Whether there was anything to push."""
    tracked = git("rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{remote}")
    if tracked == git("rev-parse", branch):
        return False
    lease = ["--force-with-lease"] if tracked else []
    push = subprocess.run(
        ["git", "push", "--quiet", *lease, "origin", f"{branch}:refs/heads/{remote}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if push.returncode != 0:
        refuse(f"git push to {remote} failed: {push.stderr.strip()}")
    return True


def pull_request(slug: str, remote: str) -> dict | None:
    rows = json.loads(
        gh(
            "pr",
            "list",
            "--repo",
            slug,
            "--head",
            remote,
            "--state",
            "open",
            "--json",
            "number,title,isDraft,labels,body",
        )
    )
    return rows[0] if rows else None


def ensure_pull_request(slug: str, remote: str, base: str, args, mark: str) -> dict:
    body = "\n\n".join(part for part in ((args.body or "").rstrip(), mark) if part)
    given = ["--body-file", "-"]
    found = pull_request(slug, remote)
    if found is not None:
        if args.title:
            number = str(found["number"])
            edit = ["pr", "edit", number, "--repo", slug, "--title", args.title]
            gh(*edit, *(given if args.body else []), payload=body)
            found["title"] = args.title
            found["body"] = body if args.body else found.get("body")
        return found
    if not args.title:
        refuse("usage: a transaction with no pull request yet needs --title")
    gh(
        "pr",
        "create",
        "--repo",
        slug,
        "--draft",
        "--base",
        base,
        "--head",
        remote,
        "--title",
        args.title,
        *given,
        payload=body,
    )
    found = pull_request(slug, remote)
    if found is None:
        refuse(f"the pull request for {remote} did not appear — run it again")
    found["born"] = True
    return found


def is_light(pr: dict) -> bool:
    return any(label.get("name") == LIGHT_LABEL for label in pr.get("labels") or [])


def set_light(slug: str, pr: dict, light: bool) -> None:
    if light == is_light(pr):
        return
    if light:
        gh(
            "label",
            "create",
            LIGHT_LABEL,
            "--repo",
            slug,
            "--force",
            "--description",
            LIGHT_DESCRIPTION,
            "--color",
            "ededed",
        )
    flag = "--add-label" if light else "--remove-label"
    gh("pr", "edit", str(pr["number"]), "--repo", slug, flag, LIGHT_LABEL)
    pr["labels"] = [{"name": LIGHT_LABEL}] if light else []


def ensure_stack(slug: str, numbers: list[int]) -> None:
    if len(numbers) < 2:
        return
    found = json.loads(gh("api", f"repos/{slug}/stacks?pull_request={numbers[0]}"))
    if not found:
        gh(
            "api",
            f"repos/{slug}/stacks",
            "--method",
            "POST",
            "--input",
            "-",
            payload=json.dumps({"pull_requests": numbers}),
        )
        return
    held = [member["number"] for member in found[0]["pull_requests"]]
    missing = [number for number in numbers if number not in held]
    if missing:
        gh(
            "api",
            f"repos/{slug}/stacks/{found[0]['number']}/add",
            "--method",
            "POST",
            "--input",
            "-",
            payload=json.dumps({"pull_requests": missing}),
        )


def checks(slug: str, pr: dict) -> list[tuple[str, str]]:
    """(check, pass | fail | pending) of the newest run of each workflow on the head: a
    head has several, and the one from the draft's opening skipped its gated jobs. A
    check is judged by its conclusion; its status can stay "in progress" after the
    end. (docs/research/github-stacked-pr-2026.md)"""
    rows = reported(slug, pr)
    newest: dict[str, int] = {}
    for row in rows:
        if (run := run_id(row)) is not None:
            workflow = row.get("workflowName") or ""
            newest[workflow] = max(newest.get(workflow, 0), run)
    out = []
    for row in rows:
        run = run_id(row)
        if run is not None and run != newest[row.get("workflowName") or ""]:
            continue
        if row.get("__typename") == "StatusContext":
            state = row.get("state")
            verdict = (
                "pass"
                if state == "SUCCESS"
                else "fail"
                if state in ("FAILURE", "ERROR")
                else "pending"
            )
        elif not (conclusion := row.get("conclusion")):
            verdict = "pending"
        else:
            verdict = "pass" if conclusion in PASSING else "fail"
        out.append((str(row.get("name") or row.get("context") or "?"), verdict))
    return out


def reported(slug: str, pr: dict) -> list[dict]:
    """Nothing yet and a failed query both read as empty, so the caller waits. A fine-
    grained token may not read check runs, and one of them fails the whole query:
    then the pull request is read `narrow`."""
    if not pr.get("narrow"):
        fields = "headRefOid,statusCheckRollup"
        out, reason = run_gh(
            ["pr", "view", str(pr["number"]), "--repo", slug, "--json", fields]
        )
        if REFUSED not in reason:
            view = json.loads(out) if out else {}
            shown = view.get("headRefOid") == pr["head"]
            return (view.get("statusCheckRollup") or []) if shown else []
        pr["narrow"] = True
    return narrow_rows(slug, pr)


def narrow_rows(slug: str, pr: dict) -> list[dict]:
    """What a fine-grained token can read. Half an answer would pass for a green other
    half, so it is none."""
    answers = []
    for query in (
        f"actions/runs?head_sha={pr['head']}&per_page=100",
        f"commits/{pr['head']}/status?per_page=100",
    ):
        out, reason = run_gh(["api", f"repos/{slug}/{query}"])
        if REFUSED in reason:
            refuse(
                f"GitHub refuses this token the checks of #{pr['number']}: grant it"
                f" read access to Actions and Commit statuses ({reason})."
            )
        if out is None:
            return []
        answers.append(json.loads(out))
    runs, statuses = answers
    return [
        {
            "name": run["name"],
            "workflowName": run["workflow_id"],
            "conclusion": ""
            if run["conclusion"] in (None, "action_required")
            else run["conclusion"].upper(),
            "detailsUrl": run["html_url"],
        }
        for run in runs["workflow_runs"]
    ] + [
        {
            "__typename": "StatusContext",
            "context": status["context"],
            "state": status["state"].upper(),
        }
        for status in statuses["statuses"]
    ]


def run_id(row: dict) -> int | None:
    match = RUN_RE.search(str(row.get("detailsUrl") or ""))
    return int(match.group(1)) if match else None


def runs(slug: str, pr: dict) -> list[dict]:
    return [row for row in reported(slug, pr) if run_id(row) is not None]


def stack_verdict(slug: str, pulls: list[dict]) -> int | None:
    """Every member is judged, not the top alone. Refuses on a failure; returns the
    first one still waiting."""
    waiting = None
    for pr in pulls:
        reported = checks(slug, pr)
        failed = sorted({name for name, verdict in reported if verdict == "fail"})
        if failed:
            refuse(f"#{pr['number']} has failing checks: {', '.join(failed)}")
        if not reported or any(verdict == "pending" for _, verdict in reported):
            waiting = waiting or pr["number"]
    return waiting


def name_by_pull_request(slug: str) -> None:
    """GitHub would name a one-commit pull request's squash by that commit."""
    setting = gh("api", f"repos/{slug}", "--jq", ".squash_merge_commit_title")
    if setting.strip() == "PR_TITLE":
        return
    changed, reason = run_gh(
        [
            "api",
            f"repos/{slug}",
            "--method",
            "PATCH",
            "-f",
            "squash_merge_commit_title=PR_TITLE",
        ]
    )
    if changed is None:
        refuse(
            "This stack's commits would not be named by their pull requests: set"
            " the repository's squash commit title to the pull request title"
            f" (Settings > General > Pull Requests), then run land again ({reason})."
        )


def merge(slug: str, pulls: list[dict]) -> None:
    top = pulls[-1]["number"]
    request = {"merge_method": "squash", "merge_action": "direct_merge"}
    if len(pulls) == 1:
        request["commit_title"] = f"{pulls[0]['title']} (#{top})"
    else:
        name_by_pull_request(slug)
    path = f"repos/{slug}/pulls/{top}/merge-async"
    outcome = json.loads(
        gh("api", path, "--method", "PUT", "--input", "-", payload=json.dumps(request))
    )
    deadline = time.monotonic() + MERGE_WAIT_SECONDS
    while outcome.get("status") == "pending" and time.monotonic() < deadline:
        time.sleep(3)
        uuid = (outcome.get("details") or {}).get("uuid")
        outcome = json.loads(gh("api", f"{path}/{uuid}"))
    if outcome.get("status") != "merged":
        message = (outcome.get("details") or {}).get("message", "no reason given")
        refuse(
            f"the merge of #{top} did not complete ({outcome.get('status')}): {message}"
        )


def retire_own_names(branches: list[str]) -> list[str]:
    """A transaction may stand on the remote under its local name too, pushed for a
    later attempt. That goes only where the branch has held what stands there; returns
    the ones that hold another's work."""
    heads = git("ls-remote", "origin", *(f"refs/heads/{name}" for name in branches))
    left = []
    for line in (heads or "").splitlines():
        commit, ref = line.split("\t")
        name = ref.removeprefix("refs/heads/")
        if commit in (git("reflog", "show", "--format=%H", ref) or "").split():
            git(
                "push",
                "--quiet",
                f"--force-with-lease={ref}:{commit}",
                "origin",
                f":{ref}",
            )
        else:
            left.append(name)
    return left


def settle(base: str, branches: list[str], remotes: list[str]) -> str:
    """Leave no trace of a landed stack. Where another worktree has the base checked
    out, this one ends detached on it; returns that other one, or ""."""
    for remote in remotes:
        subprocess.run(
            ["git", "push", "--quiet", "origin", "--delete", remote],
            capture_output=True,
            check=False,
        )
    fetch("--prune", "origin")
    # This checkout is on the transaction, so whoever holds the base is another.
    held = git("for-each-ref", "--format=%(worktreepath)", f"refs/heads/{base}") or ""
    target = ("--detach", f"origin/{base}") if held else (base,)
    if git("switch", "--quiet", *target) is None:
        refuse(f"the stack is merged, but switching to {base} failed — settle by hand")
    if not held and git("merge", "--quiet", "--ff-only", f"origin/{base}") is None:
        refuse(f"the stack is merged, but {base} did not fast-forward — settle by hand")
    for branch in branches:
        git("branch", "--quiet", "-D", branch)
    return held


def follow(base: str, holder: str) -> bool:
    """Bring the worktree that has the base along, where the repository asks for it
    (`git config tx.baseFollows true`). False when it could not come."""
    if git("config", "--type=bool", "--get", "tx.baseFollows") != "true":
        return True
    merged = git("-C", holder, "merge", "--quiet", "--ff-only", f"origin/{base}")
    return merged is not None


def prepare(
    args, *, landing: bool
) -> tuple[str, str, list[str], list[str], list[dict]]:
    base = resolve_base_or_exit()
    branch = current_branch()
    if branch in (None, "HEAD", base):
        refuse(f"On '{branch}' there is nothing to land: switch to the branch first.")
    if git("status", "--porcelain"):
        refuse(
            "Working tree is not clean: commit what belongs to the transaction first."
        )
    if not fetch_base(base):
        refuse(f"git fetch origin {base} failed — check the remote and retry.")
    if base_ahead_count(base):
        refuse(f"origin/{base} has moved — sync first: {rebase_cmd(base)}")
    remote = args.remote or branch_note(branch, "remote")
    if not remote:
        refuse("usage: name the remote branch — <prefix>/<scope>/<slug>")
    if not landing and is_parked(branch):
        refuse(f"'{branch}' is parked already.")
    if above := opened_on(branch):
        refuse(
            f"'{above[0]}' is opened on '{branch}' — close from the top of the stack."
        )
    note_branch(branch, "remote", remote)
    made, failed = memory_check(base)
    if failed:
        refuse(f"memory-check fails, so nothing was published:\n{failed}")

    slug = gh(
        "repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner"
    ).strip()
    branches = chain(branch)
    remotes = [branch_note(member, "remote") or "" for member in branches]
    if not all(remotes):
        refuse(f"A transaction under '{branch}' has no remote branch on record.")
    pushed = [publish(*pair) for pair in zip(branches, remotes)]
    pulls = []
    for index, member_remote in enumerate(remotes):
        below = remotes[index - 1] if index else base
        if member_remote == remote:
            pulls.append(
                ensure_pull_request(
                    slug, member_remote, below, args, MARK if made else ""
                )
            )
        elif (found := pull_request(slug, member_remote)) is not None:
            pulls.append(found)
        else:
            refuse(f"The parked transaction {member_remote} has no open pull request.")
    for pr, member, moved in zip(pulls, branches, pushed):
        pr["head"], pr["pushed"] = git("rev-parse", member), moved
    ensure_stack(slug, [pr["number"] for pr in pulls])
    return base, slug, branches, remotes, pulls


def body_text(path: str) -> str:
    try:
        return sys.stdin.read() if path == "-" else Path(path).read_text()
    except OSError as error:
        raise argparse.ArgumentTypeError(str(error)) from error


def parser(entry: str) -> argparse.ArgumentParser:
    out = argparse.ArgumentParser(prog=f"tx-hook {entry}")
    out.add_argument("remote", nargs="?", help="<prefix>/<scope>/<slug>")
    out.add_argument(
        "--title", help="the conventional commit that names the transaction"
    )
    out.add_argument("--body-file", dest="body", type=body_text)
    out.add_argument(
        "--light",
        action="store_true",
        help="the gated checks add nothing to this change's correctness",
    )
    return out


def park() -> None:
    args = parser("park").parse_args()
    _, slug, branches, _, pulls = prepare(args, landing=False)
    set_light(slug, pulls[-1], args.light or is_light(pulls[-1]))
    if not pulls[-1]["isDraft"]:  # a landing that ended waiting left it ready
        gh("pr", "ready", str(pulls[-1]["number"]), "--undo", "--repo", slug)
    note_branch(branches[-1], "parked", "true")
    under = f" on #{pulls[-2]['number']}" if len(pulls) > 1 else ""
    print(f"parked {branches[-1]}: #{pulls[-1]['number']} (draft){under}")


def land() -> None:
    out = parser("land")
    out.add_argument(
        "--wait",
        type=int,
        default=CHECKS_WAIT_MINUTES,
        metavar="MINUTES",
        help="how long to wait for the checks before exiting 3",
    )
    args = out.parse_args()
    base, slug, branches, remotes, pulls = prepare(args, landing=True)
    top = pulls[-1]
    # The gate runs on the top alone, so the top speaks for the stack: it is
    # light only when every transaction in it is.
    light = (args.light or is_light(top)) and all(is_light(pr) for pr in pulls[:-1])
    set_light(slug, top, light)
    deadline = time.monotonic() + 60 * args.wait
    drafts = [pr for pr in pulls if pr["isDraft"]]
    for pr in drafts:
        # A draft opened a moment ago must have the run of its opening before
        # it is marked ready: GitHub may create that run seconds later, and one
        # created after the draft ended sees a ready pull request — the gated
        # jobs then run twice (1 landing in 9, measured 2026-12).
        settled = time.monotonic() + CHECKS_SETTLE_SECONDS
        while pr.get("born") and not runs(slug, pr) and time.monotonic() < settled:
            time.sleep(3)
        gh("pr", "ready", str(pr["number"]), "--repo", slug)
    if drafts or any(pr["pushed"] for pr in pulls):
        settled = time.monotonic() + CHECKS_SETTLE_SECONDS
        while time.monotonic() < settled:
            listed = [runs(slug, pr) for pr in pulls]
            if all(listed) and any(not row.get("conclusion") for row in listed[-1]):
                break
            time.sleep(3)
    while (waiting := stack_verdict(slug, pulls)) is not None:
        if time.monotonic() >= deadline:
            refuse(
                f"#{waiting} is still waiting on its checks — run land again.", PENDING
            )
        time.sleep(10)
    for pr in pulls:
        if MARK in (text := pr.get("body") or ""):  # it would end in the squash commit
            edit = ("pr", "edit", str(pr["number"]), "--repo", slug, "--body-file", "-")
            gh(*edit, payload=text.replace(MARK, "").rstrip())
    merge(slug, pulls)
    for name in retire_own_names(branches):
        print(f"origin/{name} stays: it holds a commit this transaction never had.")
    holder = settle(base, branches, remotes)
    print("landed " + " ".join(f"#{pr['number']}" for pr in pulls))
    if holder:
        print(
            f"Another worktree has '{base}' checked out, so this one stands detached"
            f" on origin/{base}; the next transaction opens from here."
        )
        if not follow(base, holder):
            print(f"{holder} did not follow: git merge --ff-only failed there.")
    if any(pr.get("narrow") for pr in pulls):
        print(
            "This token cannot read check runs: the workflow runs and commit"
            " statuses were judged, an App's check runs were not."
        )
