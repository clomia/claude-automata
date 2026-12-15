## ADDED Requirements

### Requirement: The brief puts the work environment in order before the memory

Which of the things an agent's work left in the environment are still needed is known only in the context that
made them. The preparation brief SHALL ask for two things, in this order: first clear, of what the agent's own
work left there, whatever it no longer needs; then bring the loop memory up to date with what the
agent now knows, with the memory's path. It SHALL name no kind of thing to clear and no way to clear it.

#### Scenario: The environment comes before the memory

- **WHEN** the brief is delivered, on a person's request or ahead of an automatic compaction
- **THEN** it asks the agent to clear what its own work left in the environment and no longer needs, and after
  that to bring the loop memory up to date

## RENAMED Requirements

- FROM: `### Requirement: A person can have the memory prepared before compacting`
- TO: `### Requirement: A person can have the loop's session prepared before compacting`

## MODIFIED Requirements

### Requirement: A person can have the loop's session prepared before compacting

`/ploop:prepare-compact` SHALL deliver the preparation brief in the turn it is run, in any session that launched
a loop, armed or paused. Only a person can run it. In a session that never launched a loop the expansion SHALL
be blocked with a reason. The brief SHALL NOT ride the skill body, which the harness re-attaches after every
compaction.

#### Scenario: Run in a loop's session

- **WHEN** a person runs `/ploop:prepare-compact` in a session that launched a loop
- **THEN** the turn carries the brief naming the loop memory's path

#### Scenario: Run where no loop was launched

- **WHEN** it is run in a session that never launched a loop
- **THEN** the expansion is blocked and nothing is delivered
