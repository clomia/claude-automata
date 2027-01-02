## ADDED Requirements

### Requirement: A wake begins a turn

A wake sent to an armed loop while no turn is under way SHALL be followed by a request of the main agent. Where the
harness writes the wake into the conversation and opens no turn, as it does while it believes that a usage limit
stands, the loop SHALL open the turn itself, once for each wake and under the plugin's own name, and the turn's end
SHALL leave the next timer. What others send the session SHALL be left as the harness treats it.

#### Scenario: The limit was lifted early

- **WHEN** a turn was refused by a usage limit, a wake after it was refused too, the limit is lifted before its reset,
  and a file is put into the inbox
- **THEN** a request goes out within seconds, and it holds the file's text

#### Scenario: The limit still stands

- **WHEN** a file is put into the inbox while every request is refused
- **THEN** at most one request goes out for it, and the loop listens on

#### Scenario: A wake that began its turn

- **WHEN** a wake is followed by a request
- **THEN** nothing more is sent for it
