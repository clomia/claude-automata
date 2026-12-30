# update-convergence Specification

## Purpose

A plugin update moves the plugins alone. What they expect of the machine and the repository — tools, settings,
seeded files, the shape of the specs — stays behind until the installed state is converged on again. This
capability governs how a repository that is behind is told so, and how a person calls the convergence.

## Requirements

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

### Requirement: The marketplace names what it stopped publishing

The marketplace manifest SHALL record, in its `renames` map, every plugin name it stops publishing — mapped
to `null`, or to the name that replaced it only where an install under the new name needs nothing more. Claude
Code then drops that name from every settings scope and switches the old install off when a machine's catalog
is refreshed, so a retired plugin stops failing at load without a convergence. The manifest SHALL NOT set
`forceRemoveDeletedPlugins`.

#### Scenario: A plugin renamed away

- **WHEN** a machine that still has the old name installed and enabled refreshes its catalog
- **THEN** the old name is gone from its user and project settings and the old install is disabled without a load error

#### Scenario: The dependents follow

- **WHEN** a plugin that depended on the old name is updated
- **THEN** its new dependency is installed with it

#### Scenario: A name leaves the published list

- **WHEN** a plugin is removed from the manifest's `plugins`
- **THEN** the same change adds it to `renames`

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

### Requirement: A release is seen to work before it is published

Before a change lands, a real Claude Code session SHALL have got it as an update of the release before, and in it a loop
SHALL have armed, worked, rested, been woken and ended — on the oldest Claude Code the kit runs on and on the newest. The
installation SHALL hold no setting but those earlier releases of `init` have written.

#### Scenario: A release that needs a new setting

- **WHEN** a change makes the launch refuse without a setting that `init` has not written before
- **THEN** the change does not land

#### Scenario: A change without a new version

- **WHEN** a plugin changed and kept its version, so that no update would bring it
- **THEN** the change does not land

### Requirement: What a session runs is what is judged

Where a plugin is installed more than once, the version judged SHALL be the one the session runs: of the installs that
reach it, the first Claude Code lists. An install reaches a session from the user's or the managed scope, or when it was
made in any folder or worktree of the session's repository.

#### Scenario: An install nothing runs

- **WHEN** a session in a subfolder runs the current version from the repository's or the user's install, and an older install of that subfolder is listed after it
- **THEN** the session starts without a notice

#### Scenario: An old install made elsewhere in the repository

- **WHEN** the first listed install that reaches the session was made in another folder or worktree of its repository and is behind
- **THEN** the notice lists the plugin, whatever newer install is listed after it
