## MODIFIED Requirements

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
