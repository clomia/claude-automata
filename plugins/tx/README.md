# tx — transactions for a repository agents write to

A transaction turns the state before it into a whole one. `/tx:open` says "I will make the state non-integral";
`/tx:close` says "it is integral again", and only then does the change reach the base branch, as one squash commit.
A transaction is an integrity boundary, not a unit of work: it may span tasks and sessions.

```
/tx:open  -> tx:plan -> tx:apply -> tx:archive -> /tx:close
 branch      OpenSpec    implement    freeze the      land: pull request, CI, squash merge, no trace left
 + seed      artifacts   and judge    record          park: stay a draft, the next one opens on top
```

A change confined to documents, or too small to touch the structure, skips the OpenSpec part. `tx:verify` is an
independent agent with a clean context; it is worth its cost for a complex change only.

## Prerequisites

- [uv](https://docs.astral.sh/uv/getting-started/installation/) and Node.js >= 26. The OpenSpec CLI runs through
  `npx` at a version tx pins; nothing is installed.
- GitHub CLI (`gh`), its token with the `workflow` scope. A fine-grained token needs write access to Contents, Pull
  requests and Workflows, and read access to Actions and Commit statuses. GitHub gives such a token no check runs, so a
  landing says when it could not see an App's; make that check required, and GitHub holds the merge for it. The first
  landing of a series sets the repository's squash title to the pull request's, which takes admin rights.

```
claude plugin install tx@claude-automata
```

## The base branch

The base is the repository's GitHub default branch, read from `origin/HEAD` and synced at every open and close. Without
an `origin` remote tx does not apply.

## Landing a series once

`land` takes any branch but the base, also one cut by hand. A closed transaction can park instead of landing. Its pull
request stays a draft and the next transaction opens on top of it; together they are a GitHub stack, and the close that
lands lands them all, one squash commit each. A job that carries the [CI gate](references/ci-gate.md) then runs once, on
the top, and not at all for a transaction closed with `--light`: the agent's judgment that the gated checks add nothing.
A parked transaction is closed; a fix to it is a transaction on top. `land` waits seven minutes for the checks and exits
3 when they still run; `--wait <minutes>` gives it longer.

## In a linked worktree

Any worktree opens and lands, several at once, also while another one has the base checked out: it ends detached on the
merged base, and the next transaction opens from there. The other worktree stays where it was, unless the repository asks
for it to come along: `git config tx.baseFollows true`.

## Archived changes

A landed change stays in `openspec/changes/archive/`, and every search answers from it. With `TX_CLEAR_ARCHIVE` at `"1"` in
the `env` of `.claude/settings.json`, archiving the next change takes out what the base already has. Nothing is lost: the
commit that landed a change keeps its papers, and `git log --stat -- openspec/changes/archive` finds it.

## The seed

`/tx:open` plants what a repository lacks, inside the transaction: the `openspec/` scaffold,
`.github/workflows/memory-check.yml` (the form of specs and documents, never their meaning), and, where the token and
the plan allow it, a ruleset that asks for pull requests and those checks. The workflow is the seed's own: a change to it
is overwritten.

`land` and `park` make the workflow's two checks themselves before they push, so a failure never leaves the machine. On a
private repository, where GitHub counts every job as a minute, the workflow then skips them for that pull request; a
skipped job reports success, and a required check stays satisfied.

## Guards

| Hook | Event | What it does |
| ---- | ----- | ------------ |
| `branch-protect-block` | edits | Blocks editing tracked files on the base and on a parked transaction |
| `base-commit-block` | `git commit` | Blocks committing there, for what an edit guard cannot see; silent where the command does not say in which directory |
| `branch-state-warn` | session start | Says what no guard will: a transaction open for long or behind the base, a rebase left halfway |
| `git-sync` | stop | Asks for a rebase when the base has moved ahead of the transaction |

`/tx:git-sync-off` pauses the last one for work a rebase would invalidate, per worktree, until `/tx:git-sync-on`. A close
rebases all the same.

They see this machine's git. A write straight to the remote is stopped only where the server's ruleset stands.
