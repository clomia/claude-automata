## ADDED Requirements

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
