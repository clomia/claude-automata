## REMOVED Requirements

### Requirement: A session behind is told at its start

**Reason**: it held a session against a record kept per checkout path, so a fresh clone of a converged repository was told it is behind.
**Migration**: "A session is told when its machine or its repository is behind" — the record is the machine's and the checkout is judged by its settings.

## ADDED Requirements

### Requirement: A session is told when its machine or its repository is behind

At a session start the plugin SHALL show one notice naming `/version-up:update` when a plugin of the session is
behind its published version, or when the session sits in a repository that adopted claude-automata and either
runs a plugin newer than this machine's record holds, or sits on settings that do not hold what that record
says init writes. A repository adopted it when its own settings enable a plugin of the marketplace. Otherwise
nothing SHALL be shown.

#### Scenario: An update is still pending

- **WHEN** a plugin of the session is behind its published version
- **THEN** the notice lists the plugins behind and names `/version-up:update`

#### Scenario: The machine never converged

- **WHEN** a session starts in an adopted repository on a machine that holds no record, or one in an earlier form
- **THEN** the notice names `/version-up:update`

#### Scenario: A plugin moved since the machine converged

- **WHEN** the session runs a plugin newer than the version the record holds, or one it does not hold
- **THEN** the notice names `/version-up:update`

#### Scenario: The repository's settings are behind

- **WHEN** the checkout's settings lack a value the record says init writes, or carry one it says init removes
- **THEN** the notice names `/version-up:update`

#### Scenario: Converged

- **WHEN** no plugin of the session is newer than the record or behind its published version, and the checkout's settings hold what the record names
- **THEN** the session starts without a notice

#### Scenario: A fresh clone or a linked worktree

- **WHEN** a session starts in another checkout of a converged repository on a converged machine, with nothing run in that checkout
- **THEN** the session starts without a notice

#### Scenario: A repository that never adopted the plugins

- **WHEN** the plugins reach the session from the user's scope alone and none is behind its published version
- **THEN** nothing is shown, whatever the machine's record holds
