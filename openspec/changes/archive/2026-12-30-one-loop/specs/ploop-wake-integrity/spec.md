## ADDED Requirements

### Requirement: Only running shells hold a stop back

Shell entries SHALL let a stop pass only while their `status` is `running` (an absent
status counts as running). A terminal-status shell SHALL NOT. That pass
SHALL be silent: a stop with running shells exits 0 without blocking the stop or
injecting any text — the sleep it allows is bounded by the heartbeat.

#### Scenario: A completed shell left in the list does not park the loop

- **WHEN** the only background task is a shell with `status: "completed"`
- **THEN** the stop is judged as any other

#### Scenario: Running shells let the stop pass silently

- **WHEN** an armed loop stops while a running shell is in `background_tasks`
- **THEN** the stop exits 0 with no stderr and no gating state written — the shell's
  exit or the heartbeat wakes the session

## MODIFIED Requirements

### Requirement: Silence wakes an armed loop within the heartbeat interval

Every stop of an armed loop SHALL arm a heartbeat — a fresh nonce and a detached 3-hour timer, alive across
context compaction — save a stop at which the loop may rest (ploop-loop). At fire time the timer SHALL exit
silently when the loop is no longer armed or a later stop has superseded its nonce, and SHALL otherwise wake the
idle session (exit 2) with a notice that directs a review of everything alive in the background. Stops outside an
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
- **AND** the notice says to kill what can never finish, relaunch bounded if needed, then continue the anchor

#### Scenario: A finished or paused loop is never woken

- **WHEN** the fire phase runs after the active marker is gone
- **THEN** it exits 0 with no output

#### Scenario: Ordinary sessions are untouched

- **WHEN** the heartbeat entry runs for a session with no active marker
- **THEN** it exits 0 without writing a nonce or starting a timer

### Requirement: A superseded timer stands down within a minute

While it sleeps, a timer SHALL watch the persisted nonce: within a
minute of a later turn end replacing it, the timer SHALL exit 0 with no output, without running the fire phase. A
nonce it cannot read SHALL leave the decision to the fire phase.

#### Scenario: A later turn end replaces the nonce mid-interval

- **WHEN** a timer is asleep and a later turn end persists a newer nonce
- **THEN** the timer exits 0 with no output within a minute, and its fire phase never runs

#### Scenario: An unreplaced nonce keeps the watch

- **WHEN** the persisted nonce stays the timer's own for the whole interval
- **THEN** the timer runs the fire phase with its session and nonce once the interval has elapsed, and ends with
  the fire phase's exit status

#### Scenario: An unreadable nonce is no evidence

- **WHEN** the persisted nonce cannot be read while the timer sleeps (a launch cleared it)
- **THEN** the timer keeps sleeping, and the fire phase decides once the interval has elapsed

## REMOVED Requirements

### Requirement: Only running shells gate the round

**Reason**: There are no rounds.

**Migration**: "Only running shells hold a stop back"
