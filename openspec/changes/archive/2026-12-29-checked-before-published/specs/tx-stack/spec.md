## ADDED Requirements

### Requirement: A transaction is checked before it is published

Where the repository has the seeded workflow, landing and parking SHALL make its two checks on the committed tree against
`origin/<base>` before anything is pushed, and SHALL refuse with what failed. A pull request opened after both passed
SHALL say so in its body. Where a check cannot be made for want of `npx`, the transaction SHALL be published without
that word.

#### Scenario: A specification that does not validate

- **WHEN** a transaction that breaks a specification or a document's form is closed
- **THEN** the closing refuses with the finding, and neither a branch nor a pull request appears

#### Scenario: A repository without the workflow

- **WHEN** a transaction is closed where the workflow file is not in the tree
- **THEN** it is published unchecked, as before
