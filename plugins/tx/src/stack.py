"""Park and land — the two endings of a closed transaction.

A closed transaction either lands — its pull request is squash-merged into the
base — or parks: its pull request stays a draft and the next transaction opens
on top of it.  Transactions parked under one another are a GitHub stack, one
pull request each, every one based on the one below, and they land together:
one request merges them all, one squash commit per transaction, and the checks
a repository gates on the stack (references/ci-gate.md) run once, on the top.

Every pull request is born a draft.  The event GitHub sends when a pull request
opens carries neither its stack nor its labels, so a gate cannot judge it; the
event sent when the draft is marked ready carries both (measured 2026-12,
docs/research in the plugin's home repository).  Landing therefore marks the
stack ready only after the stack and the labels are in place.

Both entries converge and can be run again: each step looks at what GitHub and
the clone already hold.  `land` waits for the stack's checks itself and exits 3
when they are still running after that — run it again.
"""

import argparse
import json
import re
import subprocess
import sys
import time
from typing import NoReturn

from src.repo import (
    base_ahead_count,
    branch_note,
    current_branch,
    fetch,
    fetch_base,
    git,
    is_parked,
    is_tx_branch,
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
# ready; marking it ready leaves that run's checks in place — all finished —
# so that event too is followed by this wait, for the run it starts.  A push
# needs none: a new head has no checks until its run is there.
CHECKS_SETTLE_SECONDS = 30
# One `land` waits this long on running checks, the wait above included, before
# it hands the wait back (exit 3); with the merge's own wait it stays inside
# the ten minutes a foreground command gets.
CHECKS_WAIT_SECONDS = 420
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
    """The transaction branches of a stack, bottom first, ending at `branch`."""
    out = [branch]
    while parent := branch_note(out[0], "parent"):
        if git("rev-parse", "--verify", "--quiet", f"refs/heads/{parent}") is None:
            break
        out.insert(0, parent)
    return out


def opened_on(branch: str) -> list[str]:
    """The transactions opened on top of `branch`."""
    pattern = r"^branch\..*\.txparent$"
    out = git("config", "--get-regexp", pattern, f"^{re.escape(branch)}$") or ""
    return [
        line.split()[0][len("branch.") : -len(".txparent")] for line in out.splitlines()
    ]


def publish(branch: str, remote: str) -> None:
    """Bring the remote branch a pull request comes from to the local branch."""
    tracked = git("rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{remote}")
    if tracked == git("rev-parse", branch):
        return
    lease = ["--force-with-lease"] if tracked else []
    push = subprocess.run(
        ["git", "push", "--quiet", *lease, "origin", f"{branch}:refs/heads/{remote}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if push.returncode != 0:
        refuse(f"git push to {remote} failed: {push.stderr.strip()}")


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
            "number,title,isDraft,labels",
        )
    )
    return rows[0] if rows else None


def ensure_pull_request(slug: str, remote: str, base: str, args) -> dict:
    """The transaction's pull request — opened as a draft, its title and body
    brought to what the transaction now says."""
    body = ["--body-file", args.body_file] if args.body_file else []
    found = pull_request(slug, remote)
    if found is not None:
        if args.title:
            number = str(found["number"])
            gh("pr", "edit", number, "--repo", slug, "--title", args.title, *body)
            found["title"] = args.title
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
        *(body or ["--body", ""]),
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
    """One GitHub stack holding the pull requests in order, bottom first."""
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
    """What stands for the pull request's head: (check, pass | fail | pending).

    One head can hold several runs of a workflow — a pull request born a draft
    has the run from its opening, where a gated job was skipped, and the run
    from being marked ready, where it ran.  The newest run of each workflow is
    the one that counts.  `gh pr checks` instead keeps, per check name, the one
    that started last, and a skipped job is stamped when its run ends: it
    outlasts the job that really ran and hides its result (measured 2026-12,
    gh 2.96 — docs/research/github-stacked-pr-2026.md).  So what is reported is
    read whole and ordered by run id.

    A check run is decided by its conclusion, whatever its status reads: only
    completion writes one, and GitHub was seen reporting a finished job as
    still in progress with its conclusion set — a landing that read the status
    waited on it for good (measured 2026-12, same record).
    """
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
    """What GitHub reports for the pull request's head, as rollup rows.

    Nothing reported reads as an empty list — and so do a head GitHub does not
    show yet (what it reports then belongs to the head before the push) and a
    query that failed: the caller waits.  A refusal is none of these: a
    fine-grained token cannot be granted check runs, and one of them in the
    rollup fails the whole query.  Such a pull request is read `narrow`.
    """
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
    """The rollup less the checks an App made, from what a fine-grained token
    can be granted.  A run stands for its jobs: it concludes when the last one
    has, and shows as pending before its first one exists.  One held for an
    approval reads as completed, but none of its jobs has run.  Half an answer
    would pass for a green other half, so it is none."""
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
    """The workflow run a check belongs to — None for a check no workflow made."""
    match = RUN_RE.search(str(row.get("detailsUrl") or ""))
    return int(match.group(1)) if match else None


def stack_verdict(slug: str, pulls: list[dict]) -> int | None:
    """Judge every member, not the top alone — what a transaction's own pull
    request reports (the seeded form checks on what it brings in) is no part of
    the top's checks.  Refuses on a failed check; returns the first pull
    request still waiting, or None when all are green."""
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
    """A stack's squash commits are named by GitHub from a repository setting,
    whose default takes a one-commit pull request's commit headline instead of
    its title.  Bring the setting to the title, so each transaction lands under
    the conventional commit it was closed with."""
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
    """Merge the top pull request and everything under it, one squash commit
    each named by its pull request's title, and wait for GitHub's outcome."""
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


def settle(base: str, branches: list[str], remotes: list[str]) -> bool:
    """Leave no trace of a landed stack: its remote branches, its local ones.
    The checkout ends on the merged base — on its branch, or, where another
    worktree has that checked out, detached at `origin/<base>`: that worktree is
    not the landing's to move.  True iff it ended detached."""
    for remote in remotes:
        subprocess.run(
            ["git", "push", "--quiet", "origin", "--delete", remote],
            capture_output=True,
            check=False,
        )
    fetch("--prune", "origin")
    # This checkout is on the transaction, so whoever holds the base is another.
    held = bool(git("for-each-ref", "--format=%(worktreepath)", f"refs/heads/{base}"))
    target = ("--detach", f"origin/{base}") if held else (base,)
    if git("switch", "--quiet", *target) is None:
        refuse(f"the stack is merged, but switching to {base} failed — settle by hand")
    if not held and git("merge", "--quiet", "--ff-only", f"origin/{base}") is None:
        refuse(f"the stack is merged, but {base} did not fast-forward — settle by hand")
    for branch in branches:
        git("branch", "--quiet", "-D", branch)
    return held


def prepare(
    args, *, landing: bool
) -> tuple[str, str, list[str], list[str], list[dict]]:
    """Everything parking and landing share: the transaction's stack published,
    every member's pull request in place, the stack linked."""
    base = resolve_base_or_exit()
    branch = current_branch()
    if branch is None or not is_tx_branch(branch):
        refuse(f"On '{branch}', not a transaction branch — nothing to close here.")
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

    slug = gh(
        "repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner"
    ).strip()
    branches = chain(branch)
    remotes = [branch_note(member, "remote") or "" for member in branches]
    if not all(remotes):
        refuse(f"A transaction under '{branch}' has no remote branch on record.")
    for member, its_remote in zip(branches, remotes):
        publish(member, its_remote)
    pulls = []
    for index, member_remote in enumerate(remotes):
        below = remotes[index - 1] if index else base
        if member_remote == remote:
            pulls.append(ensure_pull_request(slug, member_remote, below, args))
        elif (found := pull_request(slug, member_remote)) is not None:
            pulls.append(found)
        else:
            refuse(f"The parked transaction {member_remote} has no open pull request.")
    for pr, member in zip(pulls, branches):
        pr["head"] = git("rev-parse", member)
    ensure_stack(slug, [pr["number"] for pr in pulls])
    return base, slug, branches, remotes, pulls


def parser(entry: str) -> argparse.ArgumentParser:
    out = argparse.ArgumentParser(prog=f"tx-hook {entry}")
    out.add_argument("remote", nargs="?", help="<prefix>/<scope>/<slug>")
    out.add_argument(
        "--title", help="the conventional commit that names the transaction"
    )
    out.add_argument("--body-file")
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
    note_branch(branches[-1], "parked", "true")
    under = f" on #{pulls[-2]['number']}" if len(pulls) > 1 else ""
    print(f"parked {branches[-1]}: #{pulls[-1]['number']} (draft){under}")


def land() -> None:
    args = parser("land").parse_args()
    base, slug, branches, remotes, pulls = prepare(args, landing=True)
    top = pulls[-1]
    # The gate runs on the top alone, so the top speaks for the stack: it is
    # light only when every transaction in it is.
    light = (args.light or is_light(top)) and all(is_light(pr) for pr in pulls[:-1])
    set_light(slug, top, light)
    deadline = time.monotonic() + CHECKS_WAIT_SECONDS
    drafts = [pr for pr in pulls if pr["isDraft"]]
    for pr in drafts:
        # A draft opened a moment ago must have the run of its opening before
        # it is marked ready: GitHub may create that run seconds later, and one
        # created after the draft ended sees a ready pull request — the gated
        # jobs then run twice (1 landing in 9, measured 2026-12).
        settled = time.monotonic() + CHECKS_SETTLE_SECONDS
        while pr.get("born") and not checks(slug, pr) and time.monotonic() < settled:
            time.sleep(3)
        gh("pr", "ready", str(pr["number"]), "--repo", slug)
    if drafts:
        settled = time.monotonic() + CHECKS_SETTLE_SECONDS
        while time.monotonic() < settled:
            if any(verdict == "pending" for _, verdict in checks(slug, top)):
                break
            time.sleep(3)
    while (waiting := stack_verdict(slug, pulls)) is not None:
        if time.monotonic() >= deadline:
            refuse(
                f"#{waiting} is still waiting on its checks — run land again.", PENDING
            )
        time.sleep(10)
    merge(slug, pulls)
    detached = settle(base, branches, remotes)
    print("landed " + " ".join(f"#{pr['number']}" for pr in pulls))
    if detached:
        print(
            f"Another worktree has '{base}' checked out, so this one stands detached"
            f" on origin/{base}; the next transaction opens from here."
        )
    if any(pr.get("narrow") for pr in pulls):
        print(
            "This token cannot read check runs: the workflow runs and commit"
            " statuses were judged, an App's check runs were not."
        )
