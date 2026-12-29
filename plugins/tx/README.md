# tx — Git Transaction Workflow

Manage change as transactions. Open a branch as an integrity boundary, drive the
change through tx's own [OpenSpec](https://github.com/Fission-AI/OpenSpec)-backed
skills — plan, apply, an independent verify stage, archive — and squash-merge it
back into your base branch only when everything is clean, with guard hooks that
keep protected branches, stale transactions, and out-of-sync branches from
slipping through.

## The transaction model

**A transaction is the process of turning the prior state into an integral one.**

Whether the prior state was integral or not, by `/tx:close` the whole state
must be integral. Between `/tx:open` and `/tx:close`, it is allowed to be
non-integral.

Two declarations bound it:

- **`/tx:open`** declares: "I will make the whole state non-integral."
- **`/tx:close`** declares: "The whole state is now integral."

A transaction is **not a unit of work — it is an integrity boundary.** It does
not depend on a Claude Code session or the nature of the task; it depends only on
integrity, and can be closed only once integrity is verified. One transaction may
span several tasks and sessions at once.

## The base branch

The base branch — the integration branch transactions open from and merge back
into — is **the repository's GitHub default branch**. There is nothing to
configure: tx reads it from `origin/HEAD`, the local mirror of the remote's
default branch. The SessionStart guard heals a missing mirror, and `/tx:open`
and `/tx:close` re-sync it (`git remote set-head origin --auto`) at every
transaction boundary, so changing the default branch on GitHub is picked up
automatically. Without an `origin` remote, tx does not apply and the guards
stay silent.

## Prerequisites

- **[uv](https://docs.astral.sh/uv/getting-started/installation/)** — runs the guard hooks and tx commands.
- **Node.js >= 26** — tx drives the OpenSpec CLI through `npx` at a version
  pinned inside tx. Nothing to install or configure: no global package, no
  `openspec init` by hand, no upstream prompts. `/tx:open` seeds a repository
  that lacks the scaffold.
- **GitHub CLI (`gh`)** — `/tx:close` opens the PR, links stacks, and merges. The token
  needs the `workflow` scope: the seed commits a CI workflow file (and
  re-commits it when it drifts from the plugin's copy), and pushing it is
  rejected without that scope.
  A fine-grained token needs write access to Contents, Pull requests and
  Workflows, and read access to Actions and Commit statuses. GitHub grants such
  a token no access to check runs, so a landing judges the workflow runs and
  commit statuses and says that it did not see an App's check runs. Make such a
  check required, and GitHub itself holds the merge for it.

## Install

```
claude plugin install tx@claude-automata
claude plugin update tx@claude-automata
```

## Usage

```
/tx:open  [change description]   # cut a tx-* branch off base, seed, route the change
...plan & implement...           # tx:plan → tx:apply → verify stage (all tx-owned)
/tx:close                        # archive, docs gate, then land (squash-merge, settle every trace) or park
```

- **`/tx:open`** — from the base branch (or a linked worktree, below) with a clean tree, cuts `tx-<slug>` off
  the latest `origin/<base>` (or, on a parked transaction, on top of it), seeds
  the repo when needed (OpenSpec scaffold +
  CI workflow + a best-effort server-side branch-protection attempt), then
  routes the change: `tx:plan` for anything structural, or skipping OpenSpec
  for trivial or docs-only changes.
- **`tx:plan`** — records the change as OpenSpec artifacts (proposal, delta
  specs, design, tasks) until `validate --strict` is green; a delta-less
  change declares `skip_specs` and validates green, gated by task completion
  and CI instead. Unknowns are translated three
  ways: measure and record / adopt a reversible assumption and note it in
  design / halt the change and record why.
- **`tx:apply`** — implements task by task, then judges the implementation
  against the artifacts (completeness, correctness, consistency). The
  implementer judges in place by default; only a complex change, or a
  non-obvious edit to a complex structure, summons **`tx:verify`** — an
  independent agent with a clean context, receiving only the change-id, worth
  its cost where the implementer's own context is the risk. Its defects are
  repaired on the spot while the implementation context is still live, and a
  repair re-summons it only on the same terms; there is no retry cap — a
  transaction simply cannot close before it is integral. Pass means the spec is satisfied: only findings that
  cite an artifact coordinate gate the close, and findings beyond the
  artifacts are advisory observations.
- **`/tx:close`** — re-verifies when needed, archives the change through
  `tx:archive` (incomplete tasks block the close), rebases onto the latest
  `origin/<base>`, runs the docs-surface
  gate with a post-rebase conflict scan, then ends one of two ways. **Land**:
  opens the PR, waits for CI, squash-merges, and settles every trace — what
  the transaction brought into existence has landed in base or ceased to
  exist, and anything of uncertain origin or holding unmerged changes is
  surfaced, never deleted. **Park**: the PR stays a draft and the next
  transaction opens on top of it (below). Idempotent throughout.

## Landing a series once

Related transactions do not have to pay for CI one by one. A closed
transaction can **park** instead of landing: its pull request stays a draft,
and the next `/tx:open` cuts on top of it. Parked transactions form a GitHub
stack — one pull request per transaction, each based on the one below — and
the close that lands lands them all: one request merges the stack, one squash
commit per transaction, in order.

- A transaction stays what it is: its own integrity boundary, its own pull
  request, its own commit on the base. A parked transaction is closed — the
  guards refuse further edits and commits on it; a fix is a transaction on top.
- What a repository saves is decided by its workflows. A job that carries the
  [CI gate](references/ci-gate.md) runs once per landing, on the top of the
  stack, and not at all for a transaction closed with `--light` — the agent's
  own judgment that the gated checks add nothing to that change's correctness,
  recorded as the `tx-light` label.
- Every pull request is opened as a draft and marked ready at landing, so the
  gate judges it with its stack and labels in place. Landing waits for the
  checks of every pull request in the stack — the newest run of each workflow
  on the head it pushed — and merges only when none failed.
- Each squash commit carries its transaction's title. GitHub's default names
  a one-commit pull request by that commit instead, so landing a stack sets
  the repository's squash title to the pull request title (admin rights; a
  lone transaction is named in the merge request itself).
- `origin/<base>` moving under a stack is one rebase away: the sync remedy the
  guards print carries the parked branches along (`--update-refs`).

## In a linked worktree

git lets one worktree at a time check out the base branch. Any other worktree of
the repository opens and lands all the same — several at once, each its own
transaction — and the one that has the base is never moved:

- `/tx:open` works in a checkout that holds no commit the base lacks: detached on
  `origin/<base>`, or on the fresh branch `claude --worktree` makes.
- A landing ends there detached on the merged `origin/<base>`, and the next
  transaction opens from it. The guards hold that place as they hold the base
  branch; any other detached checkout stays free for investigation. Making and removing worktrees stays with git and
  Claude Code.

## The seed

On a repository without them, `/tx:open` plants — inside the transaction, so
they merge through the same gate:

- `openspec/` scaffold (`init --tools none`; no upstream prompts, ever).
- `.github/workflows/memory-check.yml` — CI that runs `openspec validate` and
  a docs-form-check (research filename years, provenance self-containment,
  research headers). The checks are form-only: CI proves document form, never prose meaning or
  code semantics — the verify stage and the repository's own tests carry the
  meaning. Frozen `openspec/changes/archive/` is judged only as files enter
  it through a PR — never re-judged against present-day rules, so adopting tx
  on a repository with prior history cannot wedge on that history. The file
  is seed-owned whole: any byte drift from the plugin's copy is overwritten
  on the next seed run.
- A **best-effort** server-side branch-protection attempt (PRs required, the
  seeded checks required, no force-push or deletion). The required-checks
  rule joins only once the seeded workflow is on the base branch and Actions
  is enabled — until then the rest of the ruleset holds active, and a later
  seed run converges it upward. Failure is reported in one line and never
  blocks. Where GitHub itself withholds rulesets (a private repository on a
  free plan) the seed reports `unsupported` — a settled state, not a
  failure — and converges upward if visibility or plan ever changes.
  Server-side rules make bypasses auditable rather than impossible —
  an admin token can still remove the gate.
- A one-line report when a workflow carries the [CI gate](references/ci-gate.md)
  but does not run on `ready_for_review` — its gated jobs would never run.

## Guard hooks

Four hooks keep the invariants the skills rely on. Each degrades to a silent
no-op outside a git repository, without an `origin` remote, or when uv is missing.

| Hook | Event | What it does |
| ---- | ----- | ------------ |
| `branch-protect-block` | `PreToolUse(Edit\|Write\|NotebookEdit)` | Blocks edits to **tracked** files on the base branch and on a parked transaction — open a transaction first. Untracked, new, and gitignored targets are allowed. |
| `base-commit-block` | `PreToolUse(Bash)` | Blocks `git commit` into this repository while on the base branch or a parked transaction — the other half of the same invariant (new files, shell-side edits). Commits into other repositories (`git -C <path>`) pass. |
| `branch-state-warn` | `SessionStart` (incl. after the main agent's compaction) | Heals a missing `origin/HEAD` mirror, then surfaces branch state: on the protected branch, parked transactions awaiting their landing, a transaction open > 24h, or `origin/<base>` ahead by unmerged PRs. |
| `git-sync` | `Stop` | On a `tx-*` branch, if `origin/<base>` has pulled ahead, blocks the stop and nudges a rebase — until the branch is synced. Defers while worktree-holding background work (a shell, subagent, or workflow) is in flight, so the rebase never rewrites files under it. Multi-session safe (flock, fetch throttle, announce dedupe). |

## Pause the sync nagging

A mid-flight rebase invalidates long-running analysis (large refactors, spec
sync). `/tx:git-sync-off` pauses the `git-sync` guard and the ahead warnings,
`/tx:git-sync-on` resumes them; both are idempotent. The pause is scoped
per-worktree and survives sessions — while it lingers, every session start
re-surfaces it. It never exempts `/tx:close` from rebasing.
