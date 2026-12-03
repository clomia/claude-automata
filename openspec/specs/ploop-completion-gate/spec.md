# ploop-completion-gate Specification

## Purpose
A loop's main agent cannot declare its own mission complete: every stop of an armed advisor loop is held, and
only the verdict of the advisor — an auditor the main agent convenes in a clean context — ends the loop. This
capability governs the directive each stop injects, what makes a verdict count, and how the loop treats a stop
that carries none.

## Requirements

### Requirement: Every armed stop injects the standing round directive

Every stop of an armed advisor loop (an anchor without `end: own`) that passes the background and
in-flight gates SHALL be blocked (exit 2) with the standing directive: a
verbatim narrator call for the round just sliced, the direction to re-read the anchor and keep working while
work remains, and a verbatim advisor call to run only on a completion judgment or a wanted audit. The
directive SHALL state that only the advisor can certify completion and SHALL NOT disclose the silent-exit
failsafe.

#### Scenario: Fresh launch arms without judging

- **WHEN** the first stop after /ploop:launch fires
- **THEN** the directive is injected with both verbatim calls, the audit token is
  armed, and no anomaly is recorded regardless of transcript size or token absence

#### Scenario: The steady-state directive keeps the audit as the only visible exit

- **WHEN** any directive is injected outside an anomalous re-arm
- **THEN** it contains no mention of the loop ending on unanswered directives

### Requirement: A working stop is never an anomaly

A stop in a round where the main agent ran a tool batch since the directive was armed, with the audit token
unconsumed, SHALL be treated as normal sailing: no anomaly, streak reset to zero, the directive re-armed. Where
no tool batch of the main agent was ever recorded in the loop, the stop cannot be judged and SHALL be treated
as working.

#### Scenario: Work resets the streak

- **WHEN** a stop follows real tool activity with the token unconsumed and a prior
  anomaly on record
- **THEN** the anomaly count returns to zero and the directive stands again

#### Scenario: Nothing was ever recorded

- **WHEN** a stop comes in a loop where no tool batch of the main agent was recorded at all
- **THEN** it counts as working

### Requirement: A bare stop is redirected once, then ends the loop without a verdict

A stop with the token unconsumed, in a round where the main agent ran no tool batch since the directive was
armed, SHALL count one anomaly and re-arm behind the decline notice — the sole
place the silent exit is disclosed (a further unanswered directive ends the loop,
resumable). A second consecutive anomaly SHALL end the loop with an honest cause
that names no completion: the phase stays advising and /ploop:on can resume it. How much the transcript grew
SHALL NOT enter the judgment.

#### Scenario: First silence discloses the exit

- **WHEN** a bare stop leaves the directive unanswered for the first time
- **THEN** the re-armed directive is prefixed by the decline notice naming the
  advisor's certification authority and the consequence of a second silence

#### Scenario: Second silence is the emergency stop

- **WHEN** a second consecutive anomaly occurs
- **THEN** the loop ends stating no completion verdict was issued, the phase stays
  advising, and the end notice directs a loop-log recap

#### Scenario: A long round without a tool batch

- **WHEN** a round added many transcript lines and the main agent ran no tool batch in it
- **THEN** the stop is bare

### Requirement: A malfunctioned audit is retried once

A stop that finds the audit token consumed but no report file SHALL treat the run as
a malfunction, not a verdict: one anomaly, a retry notice directing a fresh summons,
the round advancing without freezing. A second consecutive anomaly ends the loop
with the malfunction cause.

#### Scenario: Empty advisor run retried

- **WHEN** the token was consumed and the report file is absent past the in-flight
  guard
- **THEN** the directive re-arms behind the retry notice and the round counter still
  advances

### Requirement: Per-stop narration is the flight recorder

The hook SHALL cut each round's transcript slice at every armed stop of an advisor loop, and the directive
SHALL have the main agent run the narrator on it each round. The narration read at the next stop SHALL be
appended to the loop log as that round's entry; audit reports SHALL be appended verbatim as Audit entries; a
skipped narrator relay SHALL degrade to an unnarrated round, never an anomaly. The advisor's action-history
input SHALL be the loop log followed by the freshest narration.

#### Scenario: Narration lands one stop behind

- **WHEN** a stop reads a narration file produced during the finished round
- **THEN** the log gains a Round entry numbered one behind the round in progress

#### Scenario: Skipped relay degrades

- **WHEN** a stop finds no narration file
- **THEN** no Round entry is written and no anomaly is recorded

### Requirement: The advisor writes the verdict and the loop acts on it

The advisor SHALL write its verdict to the report file: a findings report, each finding citing an anchor
coordinate, or an ending token — the completion token, or the deadline-closure token for an expired-deadline
wrap-up, so the end cause is never disguised. On an ending token the report's prose SHALL join the loop log,
token lines cut, before the loop converges with a notice of that token's honest cause. A findings report SHALL
join the audit history and the loop log, and the loop goes on.

#### Scenario: Completion token converges

- **WHEN** the stop reads a report whose own line is the completion token, with
  provenance present
- **THEN** the phase moves to converged, the active gate drops, and the end notice
  reports the advisor's certification with a loop-log recap

#### Scenario: Findings report continues the loop

- **WHEN** the stop reads a report file with findings and no token
- **THEN** the report joins the audit history and the log as an Audit entry, the
  anomaly streak resets, and the next round is armed

### Requirement: A verdict needs provenance from its round

The hook SHALL honor the report file as a verdict only with provenance from this round — the audit token
consumed, or an advisor stop observed (two independent sources, so one drifting hook cannot strand the loop
unclosable). A report without provenance was not written by the gated advisor and SHALL be ignored, and
cleared at the arm.

#### Scenario: A report the advisor did not write is no verdict

- **WHEN** a report file exists at a stop with no provenance (token unconsumed,
  no advisor stop observed)
- **THEN** no verdict is recorded — the stop is judged working or bare on its
  transcript growth and the file is cleared as the next round arms

#### Scenario: Provenance survives PreToolUse drift

- **WHEN** the audit token was never consumed but an advisor stop was observed
  this round
- **THEN** the report is honored as a verdict

### Requirement: An ending token is a line of its own

An ending token SHALL count only when written alone on its own line — prose that merely mentions a token
string is not machinery. When both tokens appear, the deadline closure SHALL win, so ambiguity never certifies
completion.

#### Scenario: A prose mention of a token is not a verdict

- **WHEN** a findings report mentions a token string inside a sentence
- **THEN** the loop does not converge — the report joins the audit history as an
  ordinary finding set

#### Scenario: Deadline closure is not dressed as completion

- **WHEN** the stop reads a report whose own line is the deadline-closure token
- **THEN** the loop converges, the end notice names the expired deadline as the
  cause, and the report's unmet summary survives in the loop log without the token
