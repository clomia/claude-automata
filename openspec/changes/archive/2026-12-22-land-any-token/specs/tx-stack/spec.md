# Spec Delta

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

## ADDED Requirements

### Requirement: A refused read is not a head without checks

Where GitHub refuses the token check runs, landing SHALL judge a head by its workflow runs and commit statuses,
and once landed SHALL say that checks made by an App were not read. Refused those too, it SHALL refuse at once and
name the permissions it needs. A read that failed in any other way is no verdict: landing SHALL wait.

#### Scenario: A token refused check runs

- **WHEN** GitHub refuses the token check runs and every workflow run and commit status on the head has passed
- **THEN** the stack lands and its branches are settled, and the output says checks made by an App were not read

#### Scenario: A failure seen without check runs

- **WHEN** GitHub refuses the token check runs and the newest run of a workflow has failed
- **THEN** landing refuses and names the pull request and the workflow

#### Scenario: A run held for approval

- **WHEN** GitHub refuses the token check runs and a workflow run on the head awaits an approval
- **THEN** landing waits for it instead of judging it failed

#### Scenario: A token refused every read

- **WHEN** GitHub refuses the token the workflow runs or the commit statuses too
- **THEN** landing refuses without waiting and names the permissions to grant

#### Scenario: Half an answer

- **WHEN** the workflow runs are read and the commit statuses fail to load for a reason other than a refusal
- **THEN** landing waits instead of judging by the half it has
