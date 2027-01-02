# ploop-inbox Specification

## Purpose

A loop that lives on events hears them by many ways, and each loses some: a monitor dies with its session, a schedule
does not ring for an hour it missed, a message reaches only a live session. This capability gives a loop one place where
what arrives waits for it.

## Requirements

### Requirement: A file in the named inbox reaches the main agent

The anchor's leading frontmatter MAY hold `inbox:` with a directory — absolute, from the home directory, or from the
launch directory. While the loop is armed, a file there whose name does not begin with a dot SHALL be handed to the main
agent once its modification time has come, oldest first. The launch and every re-anchoring SHALL name the inbox. An
`inbox:` without a value SHALL block the launch. A loop whose anchor names none SHALL run as without this capability.

#### Scenario: At rest

- **WHEN** a file is put into the inbox of a resting loop
- **THEN** the session is woken with its text within seconds

#### Scenario: Ahead of time

- **WHEN** a file's modification time lies an hour ahead
- **THEN** it is handed over when that hour has come

#### Scenario: At work

- **WHEN** a file is put there while a turn is under way
- **THEN** the main agent hears it after its current tool batch, or at its stop before that stop is judged, and no
  subagent does

#### Scenario: After a turn the API failed

- **WHEN** a file is put there after a turn of the main agent ended in an API error
- **THEN** the session is woken with its text within seconds

#### Scenario: A subagent the API failed

- **WHEN** a subagent's turn ends in an API error while the main agent's is under way, and a file is put there
- **THEN** the main agent hears it as at work, and no wake lands in its turn

#### Scenario: Being written

- **WHEN** a file's name begins with a dot
- **THEN** it is left alone until it is renamed

### Requirement: What arrived is lost only to a turn that had it

A file handed over SHALL be gone from the inbox once the turn that got it has ended, and not before. A launch, a
`/ploop:on` and a session that comes back SHALL put back what no ended turn has had, before a turn of theirs ends. A
session that comes back SHALL listen to the inbox of its armed loop without waiting for a turn. Nothing SHALL be taken
for a session that is gone.

#### Scenario: The session dies

- **WHEN** the session's process ends and a file arrives after
- **THEN** the file stays, and the next loop launched on that anchor is handed it

#### Scenario: Taken, and the turn never ended

- **WHEN** a file was handed over and the session died in that turn
- **THEN** the next launch, or `/ploop:on`, hands it over again

#### Scenario: The session comes back and nobody types

- **WHEN** a session died in the turn that got a file and is resumed
- **THEN** it is woken with that file within seconds

### Requirement: Others' words are fenced

The text of a file SHALL be handed over between marks made anew each time, with the file's path, and it
SHALL be said that whose word a text is the anchor says, never the text. A text longer than the harness lets through SHALL be cut and said to be cut.

#### Scenario: A text that tries to close the fence

- **WHEN** a file's text imitates a closing mark
- **THEN** it does not match the mark of that delivery
