# ploop-rebalance Specification

## Purpose
A loop that runs for weeks needs its course reviewed, and its anchor falls behind what the work has taught.
This capability lets a person call that review, and makes it the one occasion on which the anchor is amended.

## Requirements

### Requirement: A person can call a rebalance

`/ploop:rebalance [focus]` SHALL deliver, in the turn it is run, a brief that asks the main agent to review the
loop's whole course from outside its current round and to judge it against the course a launch of today would
take; names the records to judge from and the call that amends the anchor, with what an amendment sets off; and
asks for a report to the user. Only a person can run it. It SHALL answer an armed loop and a paused one. The
brief SHALL NOT ride the skill body.

#### Scenario: Run in a loop's session

- **WHEN** a person runs `/ploop:rebalance` in a session whose loop is armed or paused
- **THEN** the turn carries the brief with the amending call and the paths of the anchor, the loop log, the
  loop memory, and the audit history where one exists

#### Scenario: Run with a focus

- **WHEN** the command is given text
- **THEN** the brief carries that text as the user's focus

#### Scenario: Run where there is nothing to rebalance

- **WHEN** the session never launched a loop, or the advisor concluded its anchor
- **THEN** the expansion is blocked with a reason and no rebalance opens

### Requirement: The anchor is amended only within a rebalance

The loop SHALL offer one way to amend the anchor: a call the main agent makes with the anchor's whole new
text, honored once per rebalance and only while that rebalance is open. A rebalance opens with the person's
command and closes at the amendment or at the stop that ends the turn, whichever comes first; a stop that only
waits on background work SHALL NOT close it. A call outside an open rebalance SHALL be refused with a reason
and change nothing.

#### Scenario: Amendment within the rebalance

- **WHEN** the main agent makes the call while the rebalance is open
- **THEN** the anchor on record becomes the new text, and a second call is refused

#### Scenario: Call outside a rebalance

- **WHEN** the call is made with no rebalance open
- **THEN** it is refused with a reason and the anchor is unchanged

#### Scenario: The turn ends

- **WHEN** the main agent's stop ends the turn of a rebalance, in an armed loop or a paused one
- **THEN** the rebalance is closed

#### Scenario: The turn waits on background work

- **WHEN** the main agent stops while its background work is still running
- **THEN** the rebalance stays open

### Requirement: An amendment keeps the kind of loop

An amendment SHALL be refused — changing nothing and leaving the rebalance open — when the new text is blank,
or when what its frontmatter declares of the loop's end and rest (`end:`, `rest:`) is unreadable or differs from
the anchor's. Every other part of the anchor, its deadline included, MAY change.

#### Scenario: The kind would change

- **WHEN** the new text declares `end: own` or `rest: own` where the anchor does not, or drops either where the
  anchor does
- **THEN** the amendment is refused and the rebalance stays open

#### Scenario: The rest changes

- **WHEN** the new text keeps the anchor's `end:` and `rest:` and changes its body or its deadline
- **THEN** the amendment is accepted

### Requirement: An amendment is recorded and governs from then on

An accepted amendment SHALL add an entry to the loop log carrying the amended text and that a rebalance the
user called made it. From then on every hand-back of a stop SHALL call the anchor amended, and every
re-anchoring after a compaction SHALL deliver the amended text as replacing the launch command's. A new launch
SHALL start unamended.

#### Scenario: A stop after the amendment

- **WHEN** the loop hands a stop back to the main agent
- **THEN** the self-audit asks it to re-read its amended anchor

#### Scenario: A compaction after the amendment

- **WHEN** the main conversation is compacted
- **THEN** the re-anchoring carries the amended text and says it replaces the launch command's

#### Scenario: An audit after the amendment

- **WHEN** the advisor audits
- **THEN** the anchor it reads is the amended text, and the loop log shows the amendment

#### Scenario: A new launch

- **WHEN** a new anchor is launched in the session
- **THEN** its stops and re-anchorings call it the anchor
