# update-convergence Specification

## Purpose

A plugin update moves the plugins alone. What they expect of the machine and the repository — tools, settings,
seeded files, the shape of the specs — stays behind until the installed state is converged on again. This
capability governs how a repository that is behind is told so, and how a person calls the convergence.

## Requirements

### Requirement: A repository behind its plugins is told at session start

At a session start where none of the session's claude-automata plugins is behind its published version, the
plugin SHALL show one notice naming `/version-up:converge` when any of them changed after `init` last recorded
a convergence of this repository on this machine, or when no readable record exists. Where a plugin is behind,
the update notice SHALL be shown instead. Where the plugins' change times or the repository cannot be read,
nothing SHALL be shown.

#### Scenario: Never converged

- **WHEN** a session starts in a repository for which this machine holds no convergence record
- **THEN** the notice names `/version-up:converge`

#### Scenario: Plugins changed after the last convergence

- **WHEN** a plugin of the session was updated after the recorded convergence
- **THEN** the notice names `/version-up:converge`

#### Scenario: Converged since the plugins last changed

- **WHEN** the record is later than every change of the session's plugins
- **THEN** the session starts without a notice

#### Scenario: An update is still pending

- **WHEN** a plugin of the session is behind its published version
- **THEN** only the update notice is shown

#### Scenario: Unreadable

- **WHEN** no change time can be read, or the session's directory is in no repository
- **THEN** nothing is shown

### Requirement: A person calls the convergence

`/version-up:converge` SHALL deliver, in the turn it is run, an instruction to make the installed state
that INSTALL.md defines hold again for this repository and this machine, with that document's address. Only a
person can run it, and the instruction SHALL NOT ride the skill body. The plugin SHALL NOT converge anything by
itself.

#### Scenario: Run by a person

- **WHEN** a person runs `/version-up:converge`
- **THEN** the turn carries the instruction and INSTALL.md's address

#### Scenario: The plugin cannot run

- **WHEN** uv cannot run the plugin's entry
- **THEN** the expansion is blocked with the reason, and nothing is delivered
