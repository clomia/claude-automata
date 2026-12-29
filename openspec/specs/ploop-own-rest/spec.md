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
loop's kind that a turn answered without a tool call rests the loop, and that it rests only while something
alive will wake it. The notice of every other loop SHALL be unchanged.

#### Scenario: Launch and compaction

- **WHEN** an own-rest loop is launched, or its context is compacted
- **THEN** the delivery carries the own-end notice with the rule of rest, then the addresses

### Requirement: The loop is asked once after work, then rests

Past the background gate, an armed own-rest loop SHALL hold its first stop and every stop before which the main
agent used a tool since the last hold. Any other stop SHALL pass with no output while something alive will start
the session's next turn: a running monitor or a scheduled wakeup. The loop stays armed. The hold SHALL offer the
rest.

#### Scenario: Nothing remains after work

- **WHEN** the main agent works, stops, and answers the hold without a tool call while a monitor runs
- **THEN** the first stop is held and the second passes, the loop still armed

#### Scenario: The hold turns up more work

- **WHEN** the main agent answers the hold with tool calls and stops again
- **THEN** that stop is held again

#### Scenario: A turn that needed no tool

- **WHEN** a resting loop is woken by an event, or spoken to by a person, and the main agent answers without a
  tool call
- **THEN** the stop passes

#### Scenario: Background work waits

- **WHEN** an own-rest loop stops with a subagent, a workflow or a running shell in the background
- **THEN** the stop exits 0 with no output, and the next stop is judged by what happened since the last hold

#### Scenario: A resumed loop is asked again

- **WHEN** a person runs `/ploop:on` and the turn stops
- **THEN** the stop is held

### Requirement: A loop nothing would wake does not rest

An armed own-rest loop that stops with neither a running monitor nor a scheduled wakeup — or whose stop does not
say — SHALL be held at every stop, as an own-end loop is, and the hold SHALL say that nothing alive would wake
it.

#### Scenario: The last monitor died

- **WHEN** the monitor a resting loop relied on ends, and the turn its end starts stops with nothing else alive
- **THEN** the stop is held with the reason, and so is every stop after it

### Requirement: Nothing of the loop wakes a resting session

A turn end at which an own-rest loop may rest — nothing awaited in the background, something alive to wake it —
SHALL leave no heartbeat timer, and SHALL supersede the timers before it. A stop that awaits background work, a
stop nothing would follow, and a turn the API failed SHALL arm the heartbeat as in any armed loop.

#### Scenario: Two days of rest

- **WHEN** an own-rest loop rests while a monitor runs, a timer of an earlier stop still asleep
- **THEN** no new timer is left, and the earlier one stands down without waking the session

#### Scenario: The turn that failed

- **WHEN** the turn an event started ends in an API error
- **THEN** the heartbeat is armed, so the event is taken up again
