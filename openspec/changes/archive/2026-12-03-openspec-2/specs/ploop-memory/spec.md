## MODIFIED Requirements

### Requirement: Every loop has a memory that outlasts compaction and reboot

An arming `/ploop:launch` SHALL provide the session's memory: a directory outside the repository and the
system temp directory, existing from the launch on. Its form is the main agent's, and the loop machinery SHALL
never read, rewrite or delete what the agent keeps there — except the candidates queue (`ploop-candidates`), a
file of the memory: the machinery reads whether it is empty, and an arming launch empties it. A launch whose
expansion is blocked SHALL change nothing of the memory.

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
