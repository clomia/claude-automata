## MODIFIED Requirements

### Requirement: A session behind is told at its start

At a session start the plugin SHALL show one notice naming `/version-up:update` when a plugin of the session is
behind its published version, or when the session sits in a repository that adopted claude-automata and runs a
plugin newer than the version last recorded for that repository on this machine, or one the record does
not hold. A repository adopted it when its own settings enable a plugin of the marketplace. Otherwise nothing
SHALL be shown.

#### Scenario: An update is still pending

- **WHEN** a plugin of the session is behind its published version
- **THEN** the notice lists the plugins behind and names `/version-up:update`

#### Scenario: Never converged

- **WHEN** a session starts in an adopted repository for which this machine holds no record of versions
- **THEN** the notice names `/version-up:update`

#### Scenario: A plugin moved since the convergence

- **WHEN** the session runs a plugin newer than the version recorded for its repository
- **THEN** the notice names `/version-up:update`

#### Scenario: Converged at what the session runs

- **WHEN** no plugin of the session is newer than its recorded version, and none is behind its published one
- **THEN** the session starts without a notice

#### Scenario: A repository that never adopted the plugins

- **WHEN** the plugins reach the session from the user's scope alone and none is behind its published version
- **THEN** nothing is shown, whatever the machine's record holds

#### Scenario: A linked worktree

- **WHEN** a session starts in a linked worktree of a repository whose main working tree converged
- **THEN** it is held against that same record

#### Scenario: A record that update wrote

- **WHEN** the repository's record on this machine was written by `update`, which observed it converged, and no plugin of the session is newer than it
- **THEN** the session starts without a notice, as with a record init wrote
