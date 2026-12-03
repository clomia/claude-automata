# update-convergence Specification

## Purpose

A plugin update moves the plugins alone. What they expect of the machine and the repository — tools, settings,
seeded files, the shape of the specs — stays behind until the installed state is converged on again. This
capability governs how a repository that is behind is told so, and how a person calls the convergence.

## Requirements

### Requirement: A repository behind its plugins is told at session start

At a session start the plugin SHALL show one notice naming `/version-up:update` when a plugin of the session is
behind its published version, or when any of them changed after `init` last recorded a convergence of this
repository on this machine, or no readable record exists. Where none is behind and the plugins' change times
or the repository cannot be read, nothing SHALL be shown.

#### Scenario: Never converged

- **WHEN** a session starts in a repository for which this machine holds no convergence record
- **THEN** the notice names `/version-up:update`

#### Scenario: Plugins changed after the last convergence

- **WHEN** a plugin of the session was updated after the recorded convergence
- **THEN** the notice names `/version-up:update`

#### Scenario: Converged since the plugins last changed

- **WHEN** the record is later than every change of the session's plugins
- **THEN** the session starts without a notice

#### Scenario: An update is still pending

- **WHEN** a plugin of the session is behind its published version
- **THEN** the notice lists the plugins behind and names `/version-up:update`

#### Scenario: Unreadable

- **WHEN** no change time can be read, or the session's directory is in no repository
- **THEN** nothing is shown

### Requirement: A person calls the convergence

`/version-up:update` SHALL deliver, in the turn it is run, an instruction to bring the installation up to date
— to run `init`, and to make the installed state that INSTALL.md defines hold again for this repository and
this machine, with that document's address. Only a person can run it, and the instruction SHALL NOT ride the
skill body.

#### Scenario: Run by a person

- **WHEN** a person runs `/version-up:update`
- **THEN** the turn carries the instruction and INSTALL.md's address

#### Scenario: The plugin cannot run

- **WHEN** uv cannot run the plugin's entry
- **THEN** the expansion is blocked with the reason, and nothing is delivered

### Requirement: The agent is told what the person is shown

The same session start SHALL tell the agent, as context, what is behind and that bringing it up to date is the
agent's work once the user agrees: to say so to the user once, and in an unattended run to leave it and report
it. That context SHALL carry what the command delivers — `init` and INSTALL.md's address. The plugin SHALL
change nothing by itself.

#### Scenario: The person does not read the notice

- **WHEN** a session starts behind and the user says nothing of it
- **THEN** the agent has been told to raise it once, and can do the whole update on the user's word

#### Scenario: An unattended run

- **WHEN** the session is an unattended run
- **THEN** the agent leaves the installation as it is and says so in its report
