# refine-concurrency Specification

## Purpose
A refine run is many agents over one repository. This capability governs which of them may run at the
same time, and how many — so a run finishes in practical time without its token throughput growing with
the size of the repository.
## Requirements
### Requirement: Independent agents of a stage run concurrently, at most four at a time

A refine workflow SHALL run the agents of one stage concurrently when none of them reads what another
writes in that same stage: the per-region sweeps, the critiques, the rebuttals, and the per-plan reviews.
It SHALL never run more than four agents at once, whatever the number of regions or plans. A stage that
reads another stage's whole output SHALL start only after every agent of that stage has ended.

#### Scenario: More independent agents than the width

- **WHEN** a stage has more than four independent agents
- **THEN** four run at once, never more, and every agent of the stage runs before the next stage starts

#### Scenario: One agent of a concurrent stage fails

- **WHEN** the call of one agent of a concurrent stage throws
- **THEN** the other agents of the stage run to their end and the run continues

### Requirement: Agents that change the project tree run one at a time

The agents that apply the plans SHALL run one at a time, in the execution order: each one changes the
tree the next one reads.

#### Scenario: Plans applied

- **WHEN** the workflow applies the ordered plans
- **THEN** no two applying agents run at the same time, and they start in the execution order

