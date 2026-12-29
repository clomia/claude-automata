# tx-stack delta

## ADDED Requirements

### Requirement: The place a landing leaves is closed

Where a landing ended detached on the merged base, the guards SHALL refuse edits to tracked files and commits as
they do on the base branch, and a session that starts there SHALL be told to open a transaction, until the
checkout is moved. A checkout detached by anyone else SHALL stay free of both.

#### Scenario: Work begins without a transaction

- **WHEN** a tracked file is edited, or a commit is made, in the linked worktree a landing left detached
- **THEN** the guard refuses it and names opening a transaction

#### Scenario: The next transaction opens there

- **WHEN** `open-tx` has cut the next branch from that place
- **THEN** edits and commits pass

#### Scenario: Investigation

- **WHEN** somebody detaches a checkout at a commit to look at it, one the base holds included
- **THEN** the guards are silent
