## ADDED Requirements

### Requirement: The worktree on the base follows where the repository asks

Where git config `tx.baseFollows` is true, a landing from another worktree SHALL fast-forward the one that has the
base checked out to the merged base, its uncommitted work kept. One that cannot be fast-forwarded SHALL stay as it is
and be named. Without that setting it SHALL stay as it is.

#### Scenario: Asked for

- **WHEN** a transaction lands from a linked worktree of such a repository
- **THEN** the worktree on the base stands at the merged base with its uncommitted files

#### Scenario: Something in the way

- **WHEN** a file there would be overwritten
- **THEN** the landing succeeds, that worktree is untouched, and the output names it

### Requirement: A landing waits as long as it is told

`land --wait <minutes>` SHALL be how long the landing waits for the checks before it leaves everything in place and
says to run it again. Without it the landing SHALL wait its default.

#### Scenario: Long checks

- **WHEN** `land --wait 90` runs and the checks end after an hour
- **THEN** the transaction lands in that one call
