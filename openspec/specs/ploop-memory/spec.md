# ploop-memory Specification

## Purpose
A loop outlives its main agent's context many times over. This capability governs the loop's memory — the
one place outside the repository where the main agent keeps what the loop must not lose to a compaction —
and how its address reaches the agent.
## Requirements
### Requirement: Every loop has a memory that outlasts compaction and reboot

A `/ploop:launch` that arms the loop SHALL provide the session's memory: a directory outside the repository
and outside the system temp directory, existing from the launch on. Its form is the main agent's to choose,
and the loop machinery SHALL never read, rewrite or delete what the agent keeps there. The one exception is
the candidates queue (`ploop-candidates`), which is a file of the memory: the machinery reads whether it is
empty, and a launch that arms the loop empties it. A launch whose expansion is blocked SHALL change nothing
of the memory.

#### Scenario: Loop armed

- **WHEN** `/ploop:launch <anchor>` arms the loop
- **THEN** the session's memory directory exists, outside the repository and outside system temp

#### Scenario: Relaunch in the same session

- **WHEN** a later launch arms a new anchor in a session whose memory already holds files and a non-empty
  queue
- **THEN** those files are untouched and the queue is empty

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

