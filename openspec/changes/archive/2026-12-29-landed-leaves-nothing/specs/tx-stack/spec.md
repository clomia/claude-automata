## ADDED Requirements

### Requirement: A landed transaction leaves no branch under its own name

Landing SHALL also delete the remote branch that carries the local name of a transaction it landed, where that
transaction has at some time held the commit the remote branch stands on. A remote branch that stands on any other commit
SHALL stay, and the landing SHALL say so.

#### Scenario: Pushed for a later attempt

- **WHEN** a transaction was pushed as `tx-<slug>`, rebased or amended since, and lands
- **THEN** no branch of that name is left on the remote

#### Scenario: Another added to it

- **WHEN** the remote `tx-<slug>` holds a commit this transaction never had
- **THEN** it stays, and the landing names it

### Requirement: What has landed leaves the tree where the repository asks

With `TX_CLEAR_ARCHIVE` at `1`, archiving a change on a transaction SHALL take out of the tree every archived change
`origin/<base>` already has. The commit that landed a change keeps its papers. Without it the archive SHALL stay as it is.

#### Scenario: The next change

- **WHEN** a repository asks for it and a change is archived on a transaction
- **THEN** the archive holds that change, and those of the transactions parked under it, alone

#### Scenario: Not asked for

- **WHEN** a repository does not ask
- **THEN** archiving removes nothing
