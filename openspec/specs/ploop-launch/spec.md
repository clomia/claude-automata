# ploop-launch Specification

## Purpose

How a loop gets its anchor, by its text or by the file it lives in, and how the outside can tell that a loop is armed.

## Requirements

### Requirement: A launch may name the file its anchor lives in

Where the text of `/ploop:launch` is the name of a file — absolute, from the home directory, or from the project — the
file's text SHALL be the anchor, read at that launch and laid whole before the main agent, or cut to what the harness
lets through and said to be cut. A name that can only have meant a file and leads to none SHALL block the launch.

#### Scenario: From the command line

- **WHEN** a session is started as `claude --permission-mode bypassPermissions "/ploop:launch notes/anchor.md"`
- **THEN** the loop is armed on that file's text

#### Scenario: No such file

- **WHEN** the launch names `notes/anchor.md` and nothing is there
- **THEN** no loop is armed, and the reason names the path

### Requirement: A changed file takes the loop over

A launch by file over an armed loop SHALL arm it anew on the file's present text, and SHALL change nothing where the text
is the one the loop already has. A launch by text over an armed loop SHALL be blocked.

#### Scenario: The anchor was edited

- **WHEN** the file changed since the loop was launched and the same launch is made again
- **THEN** the loop runs on the new text, its memory kept

### Requirement: Whether a loop is armed can be read from outside

While a session's loop is armed, and only then, the file `<session id>_active` SHALL stand in ploop's data directory,
`~/.claude/plugins/data/ploop-claude-automata/`.

#### Scenario: A program waits for the loop

- **WHEN** a program has started a session with a launch
- **THEN** the file appears when the loop is armed, and is gone when the loop is paused or has ended
