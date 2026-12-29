## ADDED Requirements

### Requirement: An amendment that would not launch is refused

An amendment SHALL be refused — changing nothing and leaving the rebalance open — when the new text is blank, or when its
frontmatter would block a launch.

#### Scenario: A blank text

- **WHEN** the amending call is given an empty or unreadable file
- **THEN** it is refused with a reason, and the call can be made again

### Requirement: An amendment governs from then on

An accepted amendment SHALL add an entry to the loop log carrying the amended text and that a rebalance the
user called made it. From then on every hold SHALL call the anchor amended, and every
re-anchoring after a compaction SHALL deliver the amended text as replacing the launch command's. A new launch
SHALL start unamended.

#### Scenario: A stop after the amendment

- **WHEN** the loop hands a stop back to the main agent
- **THEN** the hold asks it to re-read its amended anchor

#### Scenario: A compaction after the amendment

- **WHEN** the main conversation is compacted
- **THEN** the re-anchoring carries the amended text and says it replaces the launch command's

#### Scenario: A new launch

- **WHEN** a new anchor is launched in the session
- **THEN** its stops and re-anchorings call it the anchor

## MODIFIED Requirements

### Requirement: A person can call a rebalance

`/ploop:rebalance [focus]` SHALL deliver, in the turn it is run, a brief that asks the main agent to review the
loop's whole course from outside its current work and to judge it against the course a launch of today would
take; names the records to judge from and the call that amends the anchor, with what an amendment sets off; and
asks for a report to the user. Only a person can run it. It SHALL answer an armed loop and a paused one. The
brief SHALL NOT ride the skill body.

#### Scenario: Run in a loop's session

- **WHEN** a person runs `/ploop:rebalance` in a session whose loop is armed or paused
- **THEN** the turn carries the brief with the amending call and the paths of the anchor, the loop log, the
  loop memory and the transcript

#### Scenario: Run with a focus

- **WHEN** the command is given text
- **THEN** the brief carries that text as the user's focus

#### Scenario: Run where there is nothing to rebalance

- **WHEN** the session never launched a loop
- **THEN** the expansion is blocked with a reason and no rebalance opens

## REMOVED Requirements

### Requirement: An amendment keeps the kind of loop

**Reason**: There is one kind of loop.

**Migration**: "An amendment that would not launch is refused"

### Requirement: An amendment is recorded and governs from then on

**Reason**: No audit reads the amendment.

**Migration**: "An amendment governs from then on"
