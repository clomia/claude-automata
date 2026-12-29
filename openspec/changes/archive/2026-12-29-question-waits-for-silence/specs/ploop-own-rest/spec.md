# ploop-own-rest delta

## MODIFIED Requirements

### Requirement: A person's turn ends with its answer

While something alive will wake the session, a stop of an armed own-rest loop SHALL pass with no output when a
person's words opened or joined its turn, whatever the turn did. The question it leaves open SHALL be asked at the
end of the next turn no person opened, or after thirty minutes of silence — never while a turn is under way. A
command of the loop's own is no person's words. Where the harness does not say who opened a turn, none counts as a
person's.

#### Scenario: A question answered with a tool

- **WHEN** a person types a question into a resting loop's session and the main agent uses a tool to answer it
- **THEN** the stop passes, and the answer is the last thing on the screen

#### Scenario: The talk goes on

- **WHEN** the person asks again within the thirty minutes
- **THEN** the loop is not asked in between, and the wait begins anew at the end of that turn

#### Scenario: The person left

- **WHEN** thirty minutes pass after a person's turn that used a tool, and no turn has opened since
- **THEN** the session is woken with the hold, and an answer without a tool call lets it rest

#### Scenario: Work is under way when the wait ends

- **WHEN** the thirty minutes end while a turn opened since is still running
- **THEN** nothing reaches that turn, and its own end is judged as any other

#### Scenario: Nothing is owed

- **WHEN** a person's turn uses no tool and the loop was asked since its last work
- **THEN** the stop passes and no timer is left

#### Scenario: Nothing would wake it

- **WHEN** a person's turn stops with neither a running monitor nor a scheduled wakeup
- **THEN** the stop is held and says so
