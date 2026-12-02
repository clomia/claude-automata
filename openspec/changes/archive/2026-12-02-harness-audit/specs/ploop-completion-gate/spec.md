## MODIFIED Requirements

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
