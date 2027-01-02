# ploop-wake-integrity Specification

## Purpose
An armed loop that waits on background work must neither be held by work that already ended nor sleep forever
on work that never ends. This capability governs which shells let a stop pass, and the heartbeat that wakes
a silent session.

## Requirements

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

### Requirement: A wake begins a turn

A wake sent to an armed loop while no turn is under way SHALL be followed by a request of the main agent. Where the
harness writes the wake into the conversation and opens no turn, as it does while it believes that a usage limit
stands, the loop SHALL open the turn itself, once for each wake and under the plugin's own name, and the turn's end
SHALL leave the next timer. What others send the session SHALL be left as the harness treats it.

#### Scenario: The limit was lifted early

- **WHEN** a turn was refused by a usage limit, a wake after it was refused too, the limit is lifted before its reset,
  and a file is put into the inbox
- **THEN** a request goes out within seconds, and it holds the file's text

#### Scenario: The limit still stands

- **WHEN** a file is put into the inbox while every request is refused
- **THEN** at most one request goes out for it, and the loop listens on

#### Scenario: A wake that began its turn

- **WHEN** a wake is followed by a request
- **THEN** nothing more is sent for it
