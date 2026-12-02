# ploop-compaction-prep Specification

## Purpose
A compaction takes the context a loop's memory could still be corrected from. This capability governs how an
agent of a loop is told to bring the loop memory up to date before that happens — on a person's request and
ahead of an automatic compaction — without ever holding a compaction back.
## Requirements
### Requirement: A person can have the memory prepared before compacting

`/ploop:prepare-compact` SHALL deliver the preparation brief — bring the loop memory up to date with what the
agent now knows, with the memory's path — in the turn it is run, in any session that launched a loop, armed or
paused. Only a person can run it. In a session that never launched a loop the expansion SHALL be blocked with a
reason. The brief SHALL NOT ride the skill body, which the harness re-attaches after every compaction.

#### Scenario: Run in a loop's session

- **WHEN** a person runs `/ploop:prepare-compact` in a session that launched a loop
- **THEN** the turn carries the brief naming the loop memory's path

#### Scenario: Run where no loop was launched

- **WHEN** it is run in a session that never launched a loop
- **THEN** the expansion is blocked and nothing is delivered

### Requirement: An automatic compaction is announced ahead, never held

In an armed loop, an agent — the main agent or a subagent other than the loop's own advisor and narrator —
SHALL receive the same brief once between two of its compactions, at its first tool batch after either holds:
its context has come within 60,000 tokens of its model's mark, or the harness has announced a compaction of
the agent that the auto-compact window causes. The loop SHALL never block or delay a compaction. Where neither
holds, nothing SHALL be sent.

#### Scenario: Context nears the mark

- **WHEN** an agent's context reaches its model's mark minus 60,000 tokens
- **THEN** the brief reaches that agent before its next request, once

#### Scenario: The harness is compacting an agent not yet briefed

- **WHEN** the harness announces a window-caused compaction of an agent not briefed since its last one, and the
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

### Requirement: The mark is learned from the compactions the window causes

A model's mark SHALL be the context size of an agent's last answered request before that model's latest
window-caused compaction in the session — an automatic compaction announced close on the agent's activity. A
compaction of an idle conversation and one a person ran SHALL NOT move it. A context size that cannot be read
is no mark and no nearness.

#### Scenario: Window-caused compaction

- **WHEN** an automatic compaction announced close on the agent's activity lands
- **THEN** the context size of the agent's last answered request before it becomes its model's mark

#### Scenario: Idle or manual compaction

- **WHEN** the compaction is manual, or automatic after the conversation sat idle
- **THEN** the mark is unchanged

### Requirement: Every compaction's summary is told of the memory

Before any compaction of an agent of an armed loop — other than the advisor and the narrator — the loop SHALL
hand the summarizer the loop memory's path and ask it to name that path and list what the conversation
established that the memory may not hold yet.

#### Scenario: Compaction of an armed loop's agent

- **WHEN** such an agent is about to be compacted, automatically or by a person
- **THEN** the summary instructions name the loop memory and ask for what it may still lack

### Requirement: Re-anchoring answers the main conversation's compaction only

The re-anchoring after a compaction SHALL deliver the anchor to the main agent alone. A subagent's
compaction SHALL deliver nothing.

#### Scenario: A subagent is compacted

- **WHEN** a subagent of an armed loop's session is compacted
- **THEN** no anchor and no loop notice enter that subagent's context

