출처: https://github.com/clomia/claude-automata — 배포 사본이다. 사본이 표류하면 출처가 이긴다.

# CI gate — a series of transactions is checked once

`tx:close` lands a series of parked transactions together: every transaction keeps its own pull
request and its own squash commit, and one request merges them all. What a repository saves is up to
its workflows — a job that carries the gate below runs once per landing, on the top pull request of the
stack, and not at all for a transaction that declared itself light.

```yaml
on:
  pull_request:
    types: [opened, synchronize, reopened, ready_for_review]

jobs:
  heavy:
    if: >-
      ${{ !github.event.pull_request.draft
          && !contains(github.event.pull_request.labels.*.name, 'tx-light')
          && (github.event.pull_request.stack == null
              || github.event.pull_request.stack.position == github.event.pull_request.stack.size) }}
```

- **draft** — tx opens every pull request as a draft and marks it ready when it lands. The `opened`
  event carries neither the stack nor the labels; `ready_for_review` is the first event that does. The
  workflow has to list it, or its gated jobs never run — the seed reports a workflow that gates on
  `tx-light` without it.
- **tx-light** — the transaction's own judgment that the gated checks add nothing to its
  correctness. On a stack the top speaks for all: it carries the label only when every transaction
  under it does.
- **stack** — a pull request under the top is skipped; one that is alone runs.
- A job skipped by its `if:` reports success, so a required check stays satisfiable. A workflow
  skipped by an `on:` filter reports nothing, and a required check on it would wait forever.
- A head ends up with two runs of the workflow — the one from the opening, where the gated jobs were
  skipped, and the one from being marked ready. The newest run is the verdict; `gh pr checks` picks per
  check name by start time and can show the skipped job in place of the one that ran. `tx-hook land`
  reads the newest run of each workflow.
- Gate what costs. An ungated job runs on every pull request, drafts included.
- A `push` trigger on the base runs the gated jobs again for every landed commit. Where the base
  requires branches to be up to date before merging, the base only ever holds a tree the top's checks
  already ran on.
