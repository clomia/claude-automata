# ploop-wake-integrity delta

## MODIFIED Requirements

### Requirement: Silence wakes an armed loop within the heartbeat interval

Every stop of an armed loop SHALL arm a heartbeat — a fresh nonce and a detached 3-hour timer, alive across
context compaction — save a stop at which the loop may rest (ploop-own-rest). At fire time the timer SHALL exit
silently when the loop is no longer armed or a later stop has superseded its nonce, and SHALL otherwise wake the
idle session (exit 2) with a notice that directs an audit of everything alive in the background. Stops outside an
armed loop SHALL arm nothing.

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
