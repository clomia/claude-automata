## ADDED Requirements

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

## REMOVED Requirements

### Requirement: Only the advisor's verdict certifies completion

**Reason**: one requirement stated several behaviors in more text than a requirement may hold.
**Migration**: its statements and every scenario continue, unchanged in meaning, in "The advisor writes the verdict and the loop acts on it", "A verdict needs provenance from its round", "An ending token is a line of its own".
