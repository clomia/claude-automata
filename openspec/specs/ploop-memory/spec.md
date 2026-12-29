# ploop-memory Specification

## Purpose
A loop outlives its main agent's context many times over. This capability governs the loop's memory — the
place where the main agent keeps what the loop must not lose to a compaction — and how it reaches the agent.

## Requirements

### Requirement: Every loop has a memory that outlasts compaction and reboot

An arming `/ploop:launch` SHALL provide the session's memory: a directory outside the repository and the
system temp directory, existing from the launch on. Its form is its agents', and the loop machinery SHALL never
rewrite or delete what they keep there, the candidates queue (`ploop-candidates`) included; of the queue it reads
whether it is empty. A launch whose expansion is blocked SHALL change nothing of the memory.

#### Scenario: Loop armed

- **WHEN** `/ploop:launch <anchor>` arms the loop
- **THEN** the session's memory directory exists, outside the repository and outside system temp

#### Scenario: Relaunch in the same session

- **WHEN** a later launch arms a new anchor in a session whose memory already holds files and a non-empty
  queue
- **THEN** the files and the queue are untouched

#### Scenario: System temp is cleared mid-loop

- **WHEN** the system temp directory is cleared while the loop is paused or asleep
- **THEN** the memory and the queue inside it are intact

### Requirement: The memory's address is delivered wherever the queue's is

The launch that arms the loop SHALL deliver the memory's path in the launch turn, and every round directive,
every hold of an own-end loop, and every re-anchoring after a compaction SHALL re-deliver it — in one
wording, ahead of the queue address. A blocked launch SHALL deliver none.

#### Scenario: Launch turn

- **WHEN** `/ploop:launch <anchor>` arms the loop
- **THEN** the same turn carries the memory path, then the queue path

#### Scenario: Address survives compaction

- **WHEN** the launch turn has been compacted away
- **THEN** the re-anchoring carries the memory and queue addresses ahead of the anchor, within the first
  2,000 characters, and the next directive or hold carries them again

### Requirement: A loop from before the memory converges at its next stop

An armed loop launched before this capability SHALL gain its memory at its next stop, and every stop SHALL
sweep a queue found at the old address in the system temp directory into the memory's queue, entry for
entry — the agent learns the new address only from a hand-back, and a stop the background gate holds hands
nothing back.

#### Scenario: Pre-memory loop stops

- **WHEN** an armed loop with no memory directory stops while its queue in system temp holds entries
- **THEN** the memory exists, the queue inside it holds those entries, the temp file is gone, and the next
  hand-back names the new address

#### Scenario: The agent writes to the old address after a silent stop

- **WHEN** a stop the background gate held has swept the queue, and the agent then writes an entry to the old
  address
- **THEN** the next stop sweeps that entry into the memory's queue after the earlier ones

### Requirement: The anchor may name where the memory lies

The anchor's leading frontmatter MAY hold `memory:` with a path — absolute, from the home directory, or from the
launch directory. That place SHALL then be the main agent's memory in every delivery that names one. A `memory:`
without a value SHALL block the launch with a reason. A loop whose anchor names no place SHALL deliver what it
delivers without this capability.

#### Scenario: A named page

- **WHEN** an armed loop whose anchor holds `memory: notes/page.md` stops, or its main agent is compacted
- **THEN** the hold, the directive, the brief and the re-anchoring name that file under the launch directory

#### Scenario: Nothing named

- **WHEN** a loop whose anchor holds no `memory:` runs
- **THEN** its deliveries name ploop's directory, and no text of the memory is laid

### Requirement: The named place is the main agent's alone

The loop machinery SHALL only read the named place. A subagent's deliveries SHALL keep naming ploop's directory,
and the candidates queue SHALL stay there.

#### Scenario: A worker is compacted

- **WHEN** a subagent of that loop nears its compaction
- **THEN** its brief and its summary note name ploop's directory

### Requirement: The named text is laid before the main agent

Where the anchor names a file that holds text, the launch and every compaction of the main agent SHALL lay that
text before it, read anew, without costing the anchor its room. A text longer than the harness lets through SHALL
be cut and said to be cut.

#### Scenario: After a compaction

- **WHEN** the main agent of such a loop is compacted
- **THEN** the rebuilt context holds the anchor and the file's present text

#### Scenario: A new session

- **WHEN** the same anchor is launched in a new session
- **THEN** the launch turn carries the text as the earlier loop left it

#### Scenario: Too long

- **WHEN** the text exceeds the room
- **THEN** its beginning is laid, and the last line says that it goes on in the file

#### Scenario: No text to lay

- **WHEN** the named place is a directory, or a file that is empty or not there yet
- **THEN** its address is delivered and nothing is laid
