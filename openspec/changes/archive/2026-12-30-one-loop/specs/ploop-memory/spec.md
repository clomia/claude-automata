## MODIFIED Requirements

### Requirement: The memory's address is delivered wherever the queue's is

The launch that arms the loop SHALL deliver the memory's path in the launch turn, every hold,
and every re-anchoring after a compaction SHALL re-deliver it — in one
wording, ahead of the queue address. A blocked launch SHALL deliver none.

#### Scenario: Launch turn

- **WHEN** `/ploop:launch <anchor>` arms the loop
- **THEN** the same turn carries the memory path, then the queue path

#### Scenario: Address survives compaction

- **WHEN** the launch turn has been compacted away
- **THEN** the re-anchoring carries the memory and queue addresses ahead of the anchor, within the first
  2,000 characters, and the next hold carries them again

### Requirement: The anchor may name where the memory lies

The anchor's leading frontmatter MAY hold `memory:` with a path — absolute, from the home directory, or from the
launch directory. That place SHALL then be the main agent's memory in every delivery that names one. A `memory:`
without a value SHALL block the launch with a reason. A loop whose anchor names no place SHALL deliver what it
delivers without this capability.

#### Scenario: A named page

- **WHEN** an armed loop whose anchor holds `memory: notes/page.md` stops, or its main agent is compacted
- **THEN** the hold, the brief and the re-anchoring name that file under the launch directory

#### Scenario: Nothing named

- **WHEN** a loop whose anchor holds no `memory:` runs
- **THEN** its deliveries name ploop's directory, and no text of the memory is laid
