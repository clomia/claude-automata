# tx-stack delta

## MODIFIED Requirements

### Requirement: A transaction opens on the base or on a parked transaction

`open-tx` SHALL cut the new branch from the latest `origin/<base>` when run on the base, or in a checkout that
holds no commit `origin/<base>` lacks — a linked worktree beside the one that has the base; and from the head of
the parked transaction when run on one, recording that transaction as the new one's parent. Anywhere else it
SHALL refuse, naming a remedy that works in that checkout.

#### Scenario: Open on a parked transaction

- **WHEN** `open-tx` runs on a parked branch with a clean tree
- **THEN** the new branch starts at that branch's head and knows it as its parent

#### Scenario: Open on a transaction still open

- **WHEN** `open-tx` runs on a transaction branch that is not parked, with or without commits
- **THEN** it refuses

#### Scenario: Open in a linked worktree

- **WHEN** another worktree has the base checked out, and `open-tx` runs in one that is detached on it or on a
  fresh branch
- **THEN** the new branch starts at the latest `origin/<base>`, and the other worktree is as it was

#### Scenario: Several open at once

- **WHEN** `open-tx` runs in several worktrees at the same moment, the base having moved
- **THEN** each opens at the latest `origin/<base>`

#### Scenario: Open on a branch with work of its own

- **WHEN** `open-tx` runs on a branch that holds a commit `origin/<base>` lacks
- **THEN** it refuses and names both the base and the detached checkout of it

### Requirement: A stack lands together

Landing SHALL publish the transaction and every transaction parked under it, link their pull requests into one
GitHub stack, bottom first, mark them ready, and — once the top's checks are green — merge them all with one
request, one squash commit per transaction, named by that transaction's title. Then the stack's remote and
local branches SHALL be gone and the checkout on the merged base. Landing SHALL refuse on a transaction another
one is opened on.

#### Scenario: Three transactions

- **WHEN** two transactions are parked one on the other and a third lands on top
- **THEN** one stack holds the three pull requests in order, each based on the one below, and all three merge

#### Scenario: A lone transaction

- **WHEN** a transaction with nothing parked under it lands
- **THEN** its pull request merges the same way, with no stack

#### Scenario: A commit headline differs from the title

- **WHEN** a transaction whose only commit is headed otherwise than its title lands, alone or in a stack
- **THEN** its squash commit on the base carries the title

#### Scenario: Landing from under another transaction

- **WHEN** landing runs on a parked transaction that another transaction is opened on
- **THEN** it refuses and names closing from the top

#### Scenario: Another worktree has the base

- **WHEN** a transaction lands from a linked worktree while another worktree has the base checked out
- **THEN** the landing ends detached at the merged `origin/<base>` and says so, and the other worktree's branch
  and files are as they were
