## MODIFIED Requirements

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

### Requirement: The loop knows what its silence means

The launch of an own-rest loop, and every re-anchoring after a compaction, SHALL say in the notice of the
loop's kind that a turn answered without a tool call rests the loop, and, where the anchor names no inbox,
that it rests only while something alive will wake it. The notice of every other loop SHALL be unchanged.

#### Scenario: Launch and compaction

- **WHEN** an own-rest loop is launched, or its context is compacted
- **THEN** the delivery carries the own-end notice with the rule of rest, then the addresses
