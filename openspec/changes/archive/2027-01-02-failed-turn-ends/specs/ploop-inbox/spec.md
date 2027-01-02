## MODIFIED Requirements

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
