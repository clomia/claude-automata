## ADDED Requirements

### Requirement: The call for a transaction comes with the change

On the base, at the place a landing left and on a parked transaction, the start of a session SHALL NOT ask for a
transaction: the refusal of its first edit or commit there SHALL. Opening a transaction on the base SHALL name the parked
ones that have not landed.

#### Scenario: A session that changes nothing

- **WHEN** a session starts on the base and only reads
- **THEN** tx says nothing to it

#### Scenario: A session about to change a file

- **WHEN** a session on the base edits a tracked file
- **THEN** the edit is refused, and the refusal names `/tx:open`

#### Scenario: Parked and forgotten

- **WHEN** a transaction is opened on the base while others are parked
- **THEN** the opening names them

## MODIFIED Requirements

### Requirement: The place a landing leaves is closed

Where a landing ended detached on the merged base, the guards SHALL refuse edits to tracked files and commits as
they do on the base branch, until the checkout is moved. A checkout detached any other way than from a transaction to `origin/<base>`
SHALL stay free of both.

#### Scenario: Work begins without a transaction

- **WHEN** a tracked file is edited, or a commit is made, in the linked worktree a landing left detached
- **THEN** the guard refuses it and names opening a transaction

#### Scenario: The next transaction opens there

- **WHEN** `open-tx` has cut the next branch from that place
- **THEN** edits and commits pass

#### Scenario: Investigation

- **WHEN** somebody detaches a checkout at a commit to look at it, one the base holds included
- **THEN** the guards are silent
