# ploop-own-rest Specification

## Purpose

A loop without an end can run out of work while what remains waits on the outside — an answer, an hour. This
capability lets its anchor leave that judgment to the loop: asked once after work, it rests at no cost until
something wakes it, and never where nothing would.

## Requirements

### Requirement: The anchor's frontmatter declares its own rest

The anchor's leading frontmatter block SHALL accept the key `rest:`, whose one value is `own`, beside
`end: own`. An anchor without the key SHALL launch the loop it launches today, unchanged. Any other value, and
the key without `end: own`, SHALL block the launch with a reason naming the fix, changing no loop state and
delivering nothing.

#### Scenario: Own rest declared

- **WHEN** `/ploop:launch` receives an anchor whose frontmatter holds `end: own` and `rest: own`
- **THEN** the loop arms as an own-end loop that may rest

#### Scenario: A declaration that cannot hold

- **WHEN** the frontmatter holds `rest:` with another value, or without `end: own`
- **THEN** the launch is blocked with a reason naming both keys, and no anchor, log or active marker is written

### Requirement: The loop knows what its silence means

The launch of an own-rest loop, and every re-anchoring after a compaction, SHALL say in the notice of the
loop's kind that a turn answered without a tool call rests the loop, and, where the anchor names no inbox,
that it rests only while something alive will wake it. The notice of every other loop SHALL be unchanged.

#### Scenario: Launch and compaction

- **WHEN** an own-rest loop is launched, or its context is compacted
- **THEN** the delivery carries the own-end notice with the rule of rest, then the addresses

### Requirement: The loop is asked once after work, then rests

A tool the main agent of an armed own-rest loop used since the last hold SHALL leave one question open, and the
hold that asks it SHALL offer the rest. Past the background gate, a stop SHALL pass with no output while something
alive will start the session's next turn — a running monitor or a scheduled wakeup — the loop still armed; only a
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

- **WHEN** an own-rest loop stops with a subagent, a workflow or a running shell in the background
- **THEN** the stop exits 0 with no output, and the next stop is judged by what happened since the last hold

#### Scenario: A resumed loop is asked again

- **WHEN** a person runs `/ploop:on` and the turn stops, no tool used
- **THEN** the stop is held

### Requirement: A loop nothing would wake does not rest

An armed own-rest loop without an inbox that stops with neither a running monitor nor a scheduled wakeup — or whose stop does not
say — SHALL be held at every stop, as an own-end loop is, and the hold SHALL say that nothing alive would wake
it.

#### Scenario: The last monitor died

- **WHEN** the monitor a resting loop relied on ends, and the turn its end starts stops with nothing else alive
- **THEN** the stop is held with the reason, and so is every stop after it

#### Scenario: An inbox is enough

- **WHEN** a loop whose anchor names an inbox stops after work with nothing else alive
- **THEN** the stop passes and the loop rests

### Requirement: Nothing of the loop wakes a resting session

A turn end at which an own-rest loop may rest — nothing awaited in the background, something alive to wake it —
SHALL supersede the timers before it and leave none, save the one that carries an open question and, where the anchor
names an inbox, the one that listens there; the latter SHALL ask the loop again after seven days. A stop that
awaits background work, a stop nothing would follow, and a turn the API failed SHALL arm the heartbeat as in any
armed loop.

#### Scenario: Two days of rest

- **WHEN** an own-rest loop asked since its last work rests while a monitor runs, a timer of an earlier stop still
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
