# ploop-loop Specification

## Purpose

What a loop does with a stop: work left is handed back, waiting is allowed to rest where something will end it, and the end is
the main agent's to call.

## Requirements

### Requirement: A stop with work left is handed back

Past the background gate, a stop of an armed loop SHALL be blocked with the hold wherever the loop may not rest: the hour;
the call to re-read the anchor and hold the state against it; work remains, keep working now; nothing remains, do what the
anchor says comes next; only waiting remains, what to do; the addresses. No stop SHALL end the loop. Every anchor SHALL
arm this one loop, whatever its frontmatter says beside `memory:` and `inbox:`.

#### Scenario: Bare stops are held, never ended

- **WHEN** an armed loop stops again and again with nothing in the background, nothing that would wake it and no tool work
- **THEN** every stop is answered with the hold and the loop stays armed

#### Scenario: Background work waits

- **WHEN** an armed loop stops with a subagent, a workflow or a running shell in the background
- **THEN** the stop exits 0 with no output

#### Scenario: An anchor of an earlier release

- **WHEN** an anchor that holds `end: own`, `rest: own` or `deadline:`, or none of them, is launched
- **THEN** the loop is armed on it as on any other

### Requirement: The main agent ends the loop

Where nothing alive would wake the session, the hold SHALL carry the command that ends the loop, for an anchor after which
nothing comes. Run by the main agent, the command SHALL disarm the loop, ask for a report of what was reached and how it can
be seen, and name a candidates queue that still holds entries. `/ploop:on` SHALL take the loop up again. A hold that offers
the rest SHALL NOT carry the command.

#### Scenario: A mission is reached

- **WHEN** nothing is left that the anchor asks for, and the main agent runs the command
- **THEN** its stop passes, and no timer wakes the session

#### Scenario: No loop to end

- **WHEN** the command is run in a session without an armed loop
- **THEN** it refuses with a reason

### Requirement: The launch says what a stop means

A launch that arms the loop, and every re-anchoring after a compaction, SHALL say ahead of the anchor that no stop ends the
loop and that a turn answered without a tool call rests it; where the anchor names no inbox, that it rests only while
something alive will wake it; then the addresses. The launch skill's body SHALL carry none of this.

#### Scenario: A long anchor keeps the notice in view

- **WHEN** the re-anchoring runs past the harness's 10,000-character cap on a hook's context, which then delivers only its
  first 2,000 characters as a preview
- **THEN** the notice and the addresses fall within those 2,000 characters

### Requirement: The loop is asked once after work, then rests

A tool the main agent of an armed loop used since the last hold SHALL leave one question open, and the
hold that asks it SHALL offer the rest. Past the background gate, a stop SHALL pass with no output while something
alive will start the session's next turn, the loop still armed; only a
loop whose main agent used no tool since it was launched or resumed SHALL be held there, once.

#### Scenario: Nothing remains after work

- **WHEN** the main agent works and stops while a monitor runs, and four minutes pass in which no turn opens
- **THEN** the stop passes, the session is woken with the hold, and an answer without a tool call lets it rest,
  the loop still armed

#### Scenario: The hold turns up more work

- **WHEN** the main agent answers the hold with tool calls and stops again
- **THEN** that stop passes, and its question waits for the next silence

#### Scenario: A turn that needed no tool

- **WHEN** a loop asked since its last work is woken by an event, or spoken to by a person, and the main agent
  answers without a tool call
- **THEN** the stop passes and no question follows

#### Scenario: Background work waits

- **WHEN** a loop stops with a subagent, a workflow or a running shell in the background
- **THEN** the stop exits 0 with no output, and the next stop is judged by what happened since the last hold

#### Scenario: A resumed loop is asked again

- **WHEN** a person runs `/ploop:on` and the turn stops, no tool used
- **THEN** the stop is held

### Requirement: A loop nothing would wake does not rest

An armed loop without an inbox that stops with neither a running monitor nor a scheduled wakeup — or whose stop does not
say — SHALL be held at every stop, and the hold SHALL say that nothing alive would wake
it.

#### Scenario: The last monitor died

- **WHEN** the monitor a resting loop relied on ends, and the turn its end starts stops with nothing else alive
- **THEN** the stop is held with the reason, and so is every stop after it

#### Scenario: An inbox is enough

- **WHEN** a loop whose anchor names an inbox stops after work with nothing else alive
- **THEN** the stop passes and the loop rests

### Requirement: Nothing of the loop wakes a resting session

A turn end at which a loop may rest — nothing awaited in the background, something alive to wake it —
SHALL supersede the timers before it and leave none, save the one that carries an open question and, where the anchor
names an inbox, the one that listens there; the latter SHALL ask the loop again after seven days. A stop that
awaits background work, a stop nothing would follow, and a turn the API failed SHALL arm the heartbeat as in any
armed loop.

#### Scenario: Two days of rest

- **WHEN** a loop asked since its last work rests while a monitor runs, a timer of an earlier stop still
  asleep
- **THEN** no new timer is left, and the earlier one stands down without waking the session

#### Scenario: The turn that failed

- **WHEN** the turn an event started ends in an API error
- **THEN** the heartbeat is armed, so the event is taken up again

### Requirement: The question waits for silence

An open question SHALL wake the session with the hold once four minutes have passed since a turn's end and the main
agent has sent no request since, whoever opened that turn — and never while a turn is under way. Where the harness
does not say that a request went out, the question SHALL come when the wait ends.

#### Scenario: Events close together

- **WHEN** several events each open a turn that uses a tool, each within four minutes of the last one's end
- **THEN** no stop among them is held, and one hold comes four minutes after the last

#### Scenario: A person is there

- **WHEN** a person asks something, in the session or through whatever its monitor watches, and the main agent
  uses a tool to answer
- **THEN** the stop passes, and the answer is the last thing on the screen until the silence is over

#### Scenario: Work is under way when the wait ends

- **WHEN** the four minutes end while a turn opened since is still running, or one whose stop another hook held, or
  after one that a person cut
- **THEN** nothing reaches the session, and the next turn's end leaves the question anew
