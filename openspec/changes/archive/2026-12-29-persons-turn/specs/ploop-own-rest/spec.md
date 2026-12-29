# ploop-own-rest delta

## ADDED Requirements

### Requirement: A person's turn ends with its answer

While something alive will wake the session, a stop of an armed own-rest loop SHALL pass with no output when a
person's words opened or joined its turn, whatever the turn did. The question it leaves open SHALL be asked at the
end of the next turn no person opened, or once thirty minutes pass without a turn's end, whichever comes first. A
command of the loop's own is no person's words. Where the harness does not say who opened a turn, none counts as a
person's.

#### Scenario: A question answered with a tool

- **WHEN** a person types a question into a resting loop's session and the main agent uses a tool to answer it
- **THEN** the stop passes, and the answer is the last thing on the screen

#### Scenario: The talk goes on

- **WHEN** the person asks again within the thirty minutes
- **THEN** the loop is not asked in between, and the wait begins anew at the end of that turn

#### Scenario: The person left

- **WHEN** thirty minutes pass after a person's turn that used a tool, and no turn has ended since
- **THEN** the session is woken with the hold, and an answer without a tool call lets it rest

#### Scenario: Nothing is owed

- **WHEN** a person's turn uses no tool and the loop was asked since its last work
- **THEN** the stop passes and no timer is left

#### Scenario: Nothing would wake it

- **WHEN** a person's turn stops with neither a running monitor nor a scheduled wakeup
- **THEN** the stop is held and says so

## MODIFIED Requirements

### Requirement: The loop is asked once after work, then rests

Past the background gate, an armed own-rest loop SHALL hold its first stop and every stop before which the main
agent used a tool since the last hold — a person's turn apart. Any other stop SHALL pass with no output while
something alive will start the session's next turn: a running monitor or a scheduled wakeup. The loop stays armed.
The hold SHALL offer the rest.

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

### Requirement: Nothing of the loop wakes a resting session

A turn end at which an own-rest loop may rest — nothing awaited in the background, something alive to wake it —
SHALL supersede the timers before it and leave none, save the one that carries a question a person's turn left
open. A stop that awaits background work, a stop nothing would follow, and a turn the API failed SHALL arm the
heartbeat as in any armed loop.

#### Scenario: Two days of rest

- **WHEN** an own-rest loop rests while a monitor runs, a timer of an earlier stop still asleep
- **THEN** no new timer is left, and the earlier one stands down without waking the session

#### Scenario: The turn that failed

- **WHEN** the turn an event started ends in an API error
- **THEN** the heartbeat is armed, so the event is taken up again
