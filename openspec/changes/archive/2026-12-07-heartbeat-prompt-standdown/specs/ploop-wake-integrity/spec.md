## ADDED Requirements

### Requirement: A superseded timer stands down within a minute

Every turn end of an armed loop leaves a timer, so a timer that sleeps out its whole interval after being
superseded keeps one process asleep per turn end. While it sleeps, a timer SHALL watch the persisted nonce: within a
minute of a later turn end replacing it, the timer SHALL exit 0 with no output, without running the fire phase. Only a
nonce it reads and finds replaced SHALL end the watch early; one it cannot read SHALL leave the decision to the fire
phase.

#### Scenario: A later turn end replaces the nonce mid-interval

- **WHEN** a timer is asleep and a later turn end persists a newer nonce
- **THEN** the timer exits 0 with no output within a minute, and its fire phase never runs

#### Scenario: An unreplaced nonce keeps the watch

- **WHEN** the persisted nonce stays the timer's own for the whole interval
- **THEN** the timer runs the fire phase with its session and nonce once the interval has elapsed, and ends with
  the fire phase's exit status

#### Scenario: An unreadable nonce is no evidence

- **WHEN** the persisted nonce cannot be read while the timer sleeps (the round state was cleared under it)
- **THEN** the timer keeps sleeping, and the fire phase decides once the interval has elapsed

## MODIFIED Requirements

### Requirement: Silence wakes an armed loop within the heartbeat interval

Every stop of an armed loop SHALL arm a heartbeat: record a fresh nonce and continue as a detached 3-hour
timer (an `asyncRewake` Stop hook process, alive across context compaction). At fire time the timer SHALL exit
silently when the loop is no longer armed or a later stop has superseded its nonce, and SHALL otherwise end
with exit 2 — waking the idle session with a notice that directs an audit of everything alive in the
background. Stops outside an armed loop SHALL arm nothing.

#### Scenario: An armed stop arms the timer

- **WHEN** the heartbeat arm phase runs for a session whose active marker exists
- **THEN** a fresh nonce is persisted and the handoff (session, nonce, interval) is
  emitted for the hook process, which sleeps the interval and re-enters the fire
  phase with exactly that session and nonce, unless a later turn end supersedes it first

#### Scenario: A later stop supersedes the watch

- **WHEN** the fire phase runs with a nonce that no longer matches the persisted one
- **THEN** it exits 0 with no output

#### Scenario: Three hours of silence wake the session

- **WHEN** the fire phase runs with the current nonce and the loop still armed
- **THEN** it exits 2 with the heartbeat notice on stderr
- **AND** the notice says to kill what can never finish, relaunch bounded if needed, then continue or stop

#### Scenario: A finished or paused loop is never woken

- **WHEN** the fire phase runs after the active marker is gone
- **THEN** it exits 0 with no output

#### Scenario: Ordinary sessions are untouched

- **WHEN** the heartbeat entry runs for a session with no active marker
- **THEN** it exits 0 without writing a nonce or starting a timer
