# ploop-own-end delta

## MODIFIED Requirements

### Requirement: An own-end loop holds every stop

Past the background gate, an armed own-end loop SHALL block (exit 2) every stop with the hold: re-read the
anchor and hold the state against it; work remains, keep working now; nothing remains, do what the anchor says
comes next; the addresses. A deadline's status SHALL head it, inert at expiry. Stops SHALL neither write loop
state nor end the loop. Gate, heartbeat and guard SHALL be the advisor loop's. An anchor that also declares its
own rest is governed by ploop-own-rest.

#### Scenario: Bare stops are held, never ended

- **WHEN** an armed own-end loop stops again and again with nothing in the background and no tool work
- **THEN** every stop is answered with the hold, the loop stays armed, and no ledger, round slice or audit
  token exists

#### Scenario: A monitor alone changes nothing

- **WHEN** an own-end loop whose anchor declares no rest stops while a monitor runs
- **THEN** the stop is held and the heartbeat armed, as without the monitor

#### Scenario: A stray in-flight marker does not silence the hold

- **WHEN** an armed own-end loop stops with an advisor in-flight marker left over (an advisor run before the
  key was read, a missed SubagentStop)
- **THEN** the stop is answered with the hold, and the marker is left as it was

#### Scenario: Background work waits

- **WHEN** an armed own-end loop stops with a subagent, a workflow or a running shell in the background
- **THEN** the stop exits 0 with no output

#### Scenario: A deadline is information

- **WHEN** the own-end anchor's deadline has expired
- **THEN** the hold opens with the expired status and still directs keeping on while work remains
