## REMOVED Requirements

### Requirement: A repository behind its plugins is told at session start

**Reason**: it took every session that carries the plugins for one sitting in a repository that adopted them, and compared change times that a fresh install of the same version defeats.
**Migration**: "A session behind is told at its start" states the notice for both kinds of place, against a record of versions.

## ADDED Requirements

### Requirement: A session behind is told at its start

At a session start the plugin SHALL show one notice naming `/version-up:update` when a plugin of the session is
behind its published version, or when the session sits in a repository that adopted claude-automata and runs a
plugin newer than the version `init` last recorded for that repository on this machine, or one the record does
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

## MODIFIED Requirements

### Requirement: A person calls the convergence

`/version-up:update` SHALL deliver, in the turn it is run, an instruction to bring the installation up to
date. In a repository that adopted claude-automata: to run `init` and make the installed state that INSTALL.md
defines hold again, with that document's address. Anywhere else: to run `update`, which brings the machine up
and leaves the repository as it is. Only a person can run it, and the instruction SHALL NOT ride the skill
body.

#### Scenario: Run by a person

- **WHEN** a person runs `/version-up:update` in a repository that adopted claude-automata
- **THEN** the turn carries the instruction and INSTALL.md's address

#### Scenario: Run where the repository never adopted the plugins

- **WHEN** a person runs `/version-up:update` in a repository whose settings enable none of the plugins, or outside any repository
- **THEN** the turn carries the instruction to run `update`, and says the repository stays as it is

#### Scenario: The plugin cannot run

- **WHEN** uv cannot run the plugin's entry
- **THEN** the expansion is blocked with the reason, and nothing is delivered

### Requirement: The agent is told what the person is shown

The same session start SHALL tell the agent, as context, what is behind and that bringing it up to date is the
agent's work once the user agrees: to say so to the user once, and in an unattended run to leave it and report
it. That context SHALL carry what the command would deliver in that place. The plugin SHALL change nothing by
itself.

#### Scenario: The person does not read the notice

- **WHEN** a session starts behind and the user says nothing of it
- **THEN** the agent has been told to raise it once, and can do the whole update on the user's word

#### Scenario: An unattended run

- **WHEN** the session is an unattended run
- **THEN** the agent leaves the installation as it is and says so in its report
