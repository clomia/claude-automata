# ploop-compaction-at-rest Specification

## Purpose

The window compacts a loop in the middle of its work, where the raw context is worth most. A loop at rest has a
better moment, and only its main agent can tell it. This capability lets the agent choose it: offered once the
context is filling, done only when called for last, and never where that could be too early.

## Requirements

### Requirement: The hold offers a compaction at rest

Once the main agent's context has reached 70 percent of the size at which it will be compacted, a hold that offers
the rest SHALL also offer a compaction: how full the context is, when to call for it and when to leave it, and the
command that calls. Below that, where the harness does not say how full the context is, and in every loop whose
anchor declares no rest, the hold SHALL be unchanged.

#### Scenario: A filling context

- **WHEN** a resting loop whose context stands at 72 percent is asked after a silence
- **THEN** the hold carries the offer, with the figure and the command

#### Scenario: A context that shrank

- **WHEN** the context falls below 70 percent without a compaction — a rewind, a larger window
- **THEN** the next hold carries no offer

#### Scenario: A loop that never rests

- **WHEN** an advisor loop, or an own-end loop without `rest: own`, stops at any fill
- **THEN** its directive or hold says nothing of it, and the command refuses with a reason and leaves nothing

### Requirement: The call stands only as the turn's last act

The context SHALL be compacted as the turn ends when the main agent called for it and did nothing after. A tool
batch after the one that called, a stop with work awaited in the background or with nothing alive to wake the
session, the opening of another turn, and a turn that did not end with an answer SHALL each leave the context as it
is and take the call back.

#### Scenario: Called last

- **WHEN** the main agent tidies up, updates the loop memory, calls, and ends its turn while a monitor runs
- **THEN** the context is compacted once, the loop is re-anchored, still armed and at rest, and is not asked again
  until it works

#### Scenario: Work after the call

- **WHEN** the main agent uses another tool after the call
- **THEN** nothing is compacted, and the question of that work comes after the next silence

#### Scenario: An event during the compaction

- **WHEN** an event arrives while the context is being compacted
- **THEN** it opens its turn once the compaction is over

#### Scenario: No call

- **WHEN** the main agent answers the hold without calling
- **THEN** the loop rests, and its context goes on to the window as before
