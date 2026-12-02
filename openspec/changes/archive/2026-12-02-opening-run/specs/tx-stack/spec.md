## MODIFIED Requirements

### Requirement: Every pull request is born a draft

tx SHALL open each transaction's pull request as a draft — based on its parent's remote branch, or on the
base — and SHALL mark it ready only when its stack lands, after the stack is linked and the labels are in place.
A pull request opened in the same landing SHALL stay a draft until the checks its opening started are reported,
or a bounded wait has passed.

#### Scenario: Landing order

- **WHEN** a transaction lands
- **THEN** its pull request, opened as a draft, is marked ready after its stack and labels are set

#### Scenario: Opened and landed in one call

- **WHEN** landing opens the pull request itself
- **THEN** it marks the pull request ready only once the run of its opening is reported
