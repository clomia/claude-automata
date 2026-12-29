# ploop-rebalance delta

## MODIFIED Requirements

### Requirement: An amendment keeps the kind of loop

An amendment SHALL be refused — changing nothing and leaving the rebalance open — when the new text is blank,
or when what its frontmatter declares of the loop's end and rest (`end:`, `rest:`) is unreadable or differs from
the anchor's. Every other part of the anchor, its deadline included, MAY change.

#### Scenario: The kind would change

- **WHEN** the new text declares `end: own` or `rest: own` where the anchor does not, or drops either where the
  anchor does
- **THEN** the amendment is refused and the rebalance stays open

#### Scenario: The rest changes

- **WHEN** the new text keeps the anchor's `end:` and `rest:` and changes its body or its deadline
- **THEN** the amendment is accepted
