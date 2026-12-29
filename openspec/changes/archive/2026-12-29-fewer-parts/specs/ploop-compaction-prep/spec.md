## ADDED Requirements

### Requirement: An agent hears of its compaction ahead, and none is held

In an armed loop, an agent — the main agent or a subagent other than the loop's advisor and narrator — SHALL
get the same brief once between two of its compactions, at its first tool batch after either of these holds, and
otherwise never: the harness's own figures put its context within 60,000 tokens of its compaction point, or the
harness has announced an automatic compaction of the agent. The loop SHALL never block or delay a compaction.

#### Scenario: Context nears the harness's compaction point

- **WHEN** a request of the agent ends with its context within 60,000 tokens of the size at which the harness
  reports it will compact — in the agent's first cycle of a session as in any later one
- **THEN** the brief reaches that agent after the tool batch of that request, once

#### Scenario: The harness is compacting an agent not yet briefed

- **WHEN** the harness announces an automatic compaction of an agent not briefed since its last one, and the
  agent runs another tool batch before the compaction lands
- **THEN** the brief reaches that agent before its next request

#### Scenario: Right after a compaction

- **WHEN** an agent has been compacted and has answered no request since
- **THEN** no brief is sent, whatever size its context had before the compaction

#### Scenario: After the compaction

- **WHEN** that agent's context has been compacted
- **THEN** it is owed the brief again before its next compaction

#### Scenario: A briefed subagent is resumed

- **WHEN** a briefed subagent ends its turn and is resumed without having been compacted
- **THEN** it is not briefed again

#### Scenario: Compaction requested by the harness

- **WHEN** the harness is about to compact, whatever the trigger and however near the limit
- **THEN** the loop's hooks let it proceed, whatever their own processes exit with

## MODIFIED Requirements

### Requirement: The loop stands without the harness's figures

The harness's figures SHALL be read through its hooks-module interface, which is early access, and only for
the main agent and subagents on the main agent's model. Where that interface gives nothing — turned off,
failing, changed, or silent for the agent — briefs SHALL be sent on the announcement alone, and
no other behavior of the loop SHALL change.

#### Scenario: The interface gives nothing

- **WHEN** the module does not load, its hook fails, or the figure is absent
- **THEN** briefs go out on the announcement, and the loop's stops, audits and re-anchoring run
  as before

#### Scenario: A subagent on another model

- **WHEN** a subagent runs a model other than the main agent's
- **THEN** the harness's figure is not applied to it

## REMOVED Requirements

### Requirement: An automatic compaction is announced ahead, never held

**Reason**: Stated anew without the observed size, as "An agent hears of its compaction ahead, and none is held".
**Migration**: None.

### Requirement: The mark is learned from the compactions the window causes

**Reason**: The harness says itself where it compacts; the size observed in the transcript was a second answer to the same question.
**Migration**: None. Where the harness's figure is not to be had, the announcement of a compaction and the note to its summary remain.
