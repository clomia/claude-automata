# ploop-compaction-prep Specification

## Purpose
A compaction takes the context from which a loop's work environment and memory could still be put right. This
capability governs how an agent of a loop is told to clear the one and bring the other up to date before that
happens — on a person's request and ahead of an automatic compaction — without ever holding a compaction back.

## Requirements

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

### Requirement: An automatic compaction is announced ahead, never held

In an armed loop, an agent — the main agent or a subagent other than the loop's advisor and narrator — SHALL
get the same brief once between two of its compactions, at its first tool batch after any of these holds, and
otherwise never: the harness's own figures put its context within 60,000 tokens of its compaction point; its
context is within 60,000 tokens of its model's mark; or the harness has announced a window-caused compaction
of the agent. The loop SHALL never block or delay a compaction.

#### Scenario: Context nears the harness's compaction point

- **WHEN** a request of the agent ends with its context within 60,000 tokens of the size at which the harness
  reports it will compact — in the agent's first cycle of a session as in any later one
- **THEN** the brief reaches that agent after the tool batch of that request, once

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

### Requirement: The loop stands without the harness's figures

The harness's figures SHALL be read through its hooks-module interface, which is early access, and only for
the main agent and subagents on the main agent's model. Where that interface gives nothing — turned off,
failing, changed, or silent for the agent — briefs SHALL be sent on the mark and the announcement alone, and
no other behavior of the loop SHALL change.

#### Scenario: The interface gives nothing

- **WHEN** the module does not load, its hook fails, or the figure is absent
- **THEN** briefs go out on the mark and the announcement, and the loop's stops, audits and re-anchoring run
  as before

#### Scenario: A subagent on another model

- **WHEN** a subagent runs a model other than the main agent's
- **THEN** the harness's figure is not applied to it

### Requirement: The brief puts the work environment in order before the memory

Which of the things an agent's work left in the environment are still needed is known only in the context that
made them. The preparation brief SHALL ask for two things, in this order: first clear, of what the agent's own
work left there, whatever it no longer needs; then bring the loop memory up to date with what the
agent now knows, with the memory's path. It SHALL name no kind of thing to clear and no way to clear it.

#### Scenario: The environment comes before the memory

- **WHEN** the brief is delivered, on a person's request or ahead of an automatic compaction
- **THEN** it asks the agent to clear what its own work left in the environment and no longer needs, and after
  that to bring the loop memory up to date
