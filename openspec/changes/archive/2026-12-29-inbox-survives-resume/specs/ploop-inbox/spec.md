## MODIFIED Requirements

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
