# ploop-wake-integrity Specification

## Purpose
An armed loop that waits on background work must neither be held by work that already ended nor sleep forever
on work that never ends. This capability governs which shells hold a round back, and the heartbeat that wakes
a silent session.

## Requirements

### Requirement: Only running shells gate the round

Shell entries SHALL gate the round only while their `status` is `running` (an absent
status counts as running). A terminal-status shell SHALL NOT defer the advisor. Gating
SHALL be silent: a stop with running shells exits 0 without blocking the stop or
injecting any text — the sleep it allows is bounded by the heartbeat.

#### Scenario: A completed shell left in the list does not park the loop

- **WHEN** the only background task is a shell with `status: "completed"`
- **THEN** the stop proceeds to ordinary round handling (the advisor can arm)

#### Scenario: Running shells defer the advisor silently

- **WHEN** an armed loop stops while a running shell is in `background_tasks`
- **THEN** the stop exits 0 with no stderr and no gating state written — the shell's
  exit or the heartbeat wakes the session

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

### Requirement: A turn the API failed arms the heartbeat as a stop does

A turn of an armed loop that ends in an API error — an outage, a usage limit — fires no stop. It SHALL arm the
heartbeat exactly as a stop does: a fresh nonce and a detached timer of the same interval. A wake whose own
turn fails again SHALL thereby leave the next timer, so the loop resumes at the first wake the API answers.

#### Scenario: An API error ends the turn

- **WHEN** a turn of an armed loop ends in an API error
- **THEN** a fresh nonce is persisted and a timer of the heartbeat interval is left

#### Scenario: The API still refuses at the wake

- **WHEN** the heartbeat wakes the session and that turn ends in an API error again
- **THEN** that failure arms the next timer

#### Scenario: A failure outside an armed loop

- **WHEN** a turn ends in an API error in a session with no armed loop
- **THEN** nothing is armed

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
