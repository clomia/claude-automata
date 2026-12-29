## ADDED Requirements

### Requirement: A release is seen to work before it is published

Before a change lands, a real Claude Code session SHALL have got it as an update of the release before, and in it a loop
SHALL have armed, worked, rested, been woken and ended — on the oldest Claude Code the kit runs on and on the newest. The
installation SHALL hold no setting but those earlier releases of `init` have written.

#### Scenario: A release that needs a new setting

- **WHEN** a change makes the launch refuse without a setting that `init` has not written before
- **THEN** the change does not land

#### Scenario: A change without a new version

- **WHEN** a plugin changed and kept its version, so that no update would bring it
- **THEN** the change does not land
