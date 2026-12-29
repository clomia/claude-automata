## ADDED Requirements

### Requirement: A hold that offers the rest offers a compaction

Once the main agent's context has reached 70 percent of the size at which it will be compacted, a hold that offers
the rest SHALL also offer a compaction: how full the context is, when to call for it and when to leave it, and the
command that calls. Below that, where the harness does not say how full the context is, and where the
hold offers no rest, it SHALL say nothing of it.

#### Scenario: A filling context

- **WHEN** a resting loop whose context stands at 72 percent is asked after a silence
- **THEN** the hold carries the offer, with the figure and the command

#### Scenario: A context that shrank

- **WHEN** the context falls below 70 percent without a compaction — a rewind, a larger window
- **THEN** the next hold carries no offer

#### Scenario: Nothing would wake it

- **WHEN** a loop that nothing alive would wake stops at any fill
- **THEN** its hold says nothing of a compaction

## REMOVED Requirements

### Requirement: The hold offers a compaction at rest

**Reason**: No anchor declares its rest any more.

**Migration**: "A hold that offers the rest offers a compaction"
