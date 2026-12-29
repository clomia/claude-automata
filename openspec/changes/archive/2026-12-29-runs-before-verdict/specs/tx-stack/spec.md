## MODIFIED Requirements

### Requirement: Landing waits for the stack's checks

Landing SHALL judge, for every pull request of the stack, the newest run of each workflow on the head it
pushed, and every check no workflow made that its token can read. It SHALL wait while one has no reported check,
a pending one, or a head GitHub does not show yet; still waiting after its own wait, it SHALL leave everything in
place, exit with a status of its own, and say to run it again. It SHALL refuse while a check has failed. Running it again
SHALL open no second pull request.

#### Scenario: Checks still running

- **WHEN** landing's own wait ends with a pending check on a pull request of the stack
- **THEN** nothing is merged and the same call can be made again later

#### Scenario: A check failed

- **WHEN** landing finds a failed check on the top or on a pull request under it
- **THEN** it refuses and names the pull request and the check

#### Scenario: A skipped job from an earlier run

- **WHEN** a head holds a run in which a job was skipped and a newer run of the same workflow in which it failed
- **THEN** landing refuses

#### Scenario: A superseded run

- **WHEN** an earlier run on the head was cancelled or failed and a newer run of the same workflow passed
- **THEN** the earlier run does not refuse the landing

#### Scenario: A fix was just pushed

- **WHEN** landing pushes a new head and GitHub still reports the checks of the head before it
- **THEN** landing waits for the pushed head instead of judging the old one

#### Scenario: An App's check comes first

- **WHEN** landing has pushed a head or marked it ready, and an App's check on it has passed before a workflow run is
  listed
- **THEN** landing waits for a run, or for its bounded wait to pass, before it judges
