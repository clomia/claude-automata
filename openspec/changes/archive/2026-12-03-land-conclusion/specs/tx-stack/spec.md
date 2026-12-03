## ADDED Requirements

### Requirement: A check run is judged by its conclusion

Landing SHALL take a check run's verdict from its conclusion, whatever its status reads, and SHALL treat a
check run without a conclusion as pending. Only completion writes a conclusion, and GitHub can report a
finished job as still in progress.

#### Scenario: A conclusion ahead of its status

- **WHEN** GitHub reports a check run with a conclusion while its status still reads in progress
- **THEN** landing judges it by the conclusion instead of waiting on the status

#### Scenario: An unfinished check

- **WHEN** a check run has no conclusion yet
- **THEN** landing waits for it
