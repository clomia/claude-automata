## ADDED Requirements

### Requirement: The commit guard speaks of what it can tell

The guard on commits SHALL judge a commit by the directory the command writes out: the session's, one a `cd` or a `-C`
before it names. Where the shell would have to work the directory out, or nothing is there, the commit SHALL pass.

#### Scenario: A written path

- **WHEN** a command is `cd <the base's checkout> && git commit`
- **THEN** the commit is refused, and `cd <a transaction's checkout> && git commit` is not

#### Scenario: A path only the shell knows

- **WHEN** a command is `cd "$(mktemp -d)" && git commit`
- **THEN** the guard is silent

## MODIFIED Requirements

### Requirement: Only a synced, committed transaction is published

Parking and landing SHALL refuse, publishing nothing, on the base or a detached checkout, with uncommitted
changes, or behind `origin/<base>` — naming the sync remedy. That remedy SHALL carry the parked transactions
under the branch along.

#### Scenario: The base moved

- **WHEN** `origin/<base>` is ahead of the transaction
- **THEN** nothing is pushed and no pull request is opened, and the remedy is named

#### Scenario: Syncing a stack

- **WHEN** the remedy runs on the top of a stack
- **THEN** every parked branch under it is rebased with it

#### Scenario: A branch cut by hand

- **WHEN** `land` runs on a branch no `open-tx` made
- **THEN** it lands as a transaction does

### Requirement: A transaction is checked before it is published

Where the repository has the seeded workflow, landing and parking SHALL make its two checks on the committed tree against
`origin/<base>` before anything is pushed, and SHALL refuse with what failed. A pull request opened after both passed
SHALL say so in its body until it is merged. Where a check cannot be made for want of `npx`, the transaction SHALL be published without
that word.

#### Scenario: A specification that does not validate

- **WHEN** a transaction that breaks a specification or a document's form is closed
- **THEN** the closing refuses with the finding, and neither a branch nor a pull request appears

#### Scenario: A repository without the workflow

- **WHEN** a transaction is closed where the workflow file is not in the tree
- **THEN** it is published unchecked, as before
