# tx-stack Specification

## Purpose
A transaction is an integrity boundary, not a unit of CI. This capability lets a series of closed transactions
wait and land together — each still its own pull request and its own squash commit — so the checks a
repository gates run once per landing, and lets a transaction declare that those checks add nothing to it.

## Requirements

### Requirement: A closed transaction lands or parks

Closing SHALL end one of two ways. Landed, the transaction is squash-merged into the base and no trace of it
remains outside the base. Parked, its pull request stays a draft, its branch stays, and it is closed: the
guards SHALL refuse edits to tracked files and commits on a parked branch as they do on the base, and a parked
transaction SHALL NOT be parked again.

#### Scenario: Park

- **WHEN** a closed transaction is parked
- **THEN** its remote branch and a draft pull request exist, and the local branch is recorded as parked

#### Scenario: Work on a parked transaction

- **WHEN** a tracked file is edited, or a commit is made, on a parked branch
- **THEN** the guard refuses it and names opening a transaction on top

### Requirement: A transaction opens on the base or on a parked transaction

`open-tx` SHALL cut the new branch from the latest `origin/<base>` when run on the base, or in a checkout that
holds no commit `origin/<base>` lacks — a linked worktree beside the one that has the base; and from the head of
the parked transaction when run on one, recording that transaction as the new one's parent. Anywhere else it
SHALL refuse, naming a remedy that works in that checkout.

#### Scenario: Open on a parked transaction

- **WHEN** `open-tx` runs on a parked branch with a clean tree
- **THEN** the new branch starts at that branch's head and knows it as its parent

#### Scenario: Open on a transaction still open

- **WHEN** `open-tx` runs on a transaction branch that is not parked, with or without commits
- **THEN** it refuses

#### Scenario: Open in a linked worktree

- **WHEN** another worktree has the base checked out, and `open-tx` runs in one that is detached on it or on a
  fresh branch
- **THEN** the new branch starts at the latest `origin/<base>`, and the other worktree is as it was

#### Scenario: Several open at once

- **WHEN** `open-tx` runs in several worktrees at the same moment, the base having moved
- **THEN** each opens at the latest `origin/<base>`

#### Scenario: Open on a branch with work of its own

- **WHEN** `open-tx` runs on a branch that holds a commit `origin/<base>` lacks
- **THEN** it refuses and names both the base and the detached checkout of it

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

### Requirement: A stack lands together

Landing SHALL publish the transaction and every transaction parked under it, link their pull requests into one
GitHub stack, bottom first, mark them ready, and merge them all with one
request, one squash commit per transaction, named by that transaction's title. Then the stack's remote and
local branches SHALL be gone and the checkout on the merged base. Landing SHALL refuse on a transaction another
one is opened on.

#### Scenario: Three transactions

- **WHEN** two transactions are parked one on the other and a third lands on top
- **THEN** one stack holds the three pull requests in order, each based on the one below, and all three merge

#### Scenario: A lone transaction

- **WHEN** a transaction with nothing parked under it lands
- **THEN** its pull request merges the same way, with no stack

#### Scenario: A commit headline differs from the title

- **WHEN** a transaction whose only commit is headed otherwise than its title lands, alone or in a stack
- **THEN** its squash commit on the base carries the title

#### Scenario: Landing from under another transaction

- **WHEN** landing runs on a parked transaction that another transaction is opened on
- **THEN** it refuses and names closing from the top

#### Scenario: Another worktree has the base

- **WHEN** a transaction lands from a linked worktree while another worktree has the base checked out
- **THEN** the landing ends detached at the merged `origin/<base>` and says so, and the other worktree's branch
  and files are as they were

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

### Requirement: A transaction may declare itself light

Closing a transaction as light SHALL put the label `tx-light` on its pull request — except on the top of a
landing stack, which SHALL carry the label only if every transaction in the stack is light.

#### Scenario: One member is not light

- **WHEN** a stack lands whose top is light and a transaction under it is not
- **THEN** the top's label is removed before the stack is marked ready

#### Scenario: Every member is light

- **WHEN** every transaction of a landing stack is light
- **THEN** the top keeps the label

### Requirement: Only a synced, committed transaction is published

Parking and landing SHALL refuse, publishing nothing, on the base or a detached checkout, with uncommitted
changes, or behind `origin/<base>` — naming the sync remedy. That remedy SHALL carry the parked transactions
under the branch along.

#### Scenario: The base moved

- **WHEN** `origin/<base>` is ahead of the transaction
- **THEN** nothing is pushed and no pull request is opened, and the remedy is named

#### Scenario: Syncing a stack

- **WHEN** the remedy runs on the top of a stack
- **THEN** every parked branch under it is rebased with it

#### Scenario: A branch cut by hand

- **WHEN** `land` runs on a branch no `open-tx` made
- **THEN** it lands as a transaction does

### Requirement: A gate that can never run is reported

The seed SHALL report, in one line, each workflow that gates on `tx-light` without running on
`ready_for_review`. A repository whose workflows do not carry the gate SHALL get no line.

#### Scenario: Gated without the ready event

- **WHEN** a workflow mentions `tx-light` and not `ready_for_review`
- **THEN** the seed's report names that workflow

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

### Requirement: The place a landing leaves is closed

Where a landing ended detached on the merged base, the guards SHALL refuse edits to tracked files and commits as
they do on the base branch, until the checkout is moved. A checkout detached any other way than from a transaction to `origin/<base>`
SHALL stay free of both.

#### Scenario: Work begins without a transaction

- **WHEN** a tracked file is edited, or a commit is made, in the linked worktree a landing left detached
- **THEN** the guard refuses it and names opening a transaction

#### Scenario: The next transaction opens there

- **WHEN** `open-tx` has cut the next branch from that place
- **THEN** edits and commits pass

#### Scenario: Investigation

- **WHEN** somebody detaches a checkout at a commit to look at it, one the base holds included
- **THEN** the guards are silent

### Requirement: The worktree on the base follows where the repository asks

Where git config `tx.baseFollows` is true, a landing from another worktree SHALL fast-forward the one that has the
base checked out to the merged base, its uncommitted work kept. One that cannot be fast-forwarded SHALL stay as it is
and be named. Without that setting it SHALL stay as it is.

#### Scenario: Asked for

- **WHEN** a transaction lands from a linked worktree of such a repository
- **THEN** the worktree on the base stands at the merged base with its uncommitted files

#### Scenario: Something in the way

- **WHEN** a file there would be overwritten
- **THEN** the landing succeeds, that worktree is untouched, and the output names it

### Requirement: A landing waits as long as it is told

`land --wait <minutes>` SHALL be how long the landing waits for the checks before it leaves everything in place and
says to run it again. Without it the landing SHALL wait its default.

#### Scenario: Long checks

- **WHEN** `land --wait 90` runs and the checks end after an hour
- **THEN** the transaction lands in that one call

### Requirement: A landed transaction leaves no branch under its own name

Landing SHALL also delete the remote branch that carries the local name of a transaction it landed, where that
transaction has at some time held the commit the remote branch stands on. A remote branch that stands on any other commit
SHALL stay, and the landing SHALL say so.

#### Scenario: Pushed for a later attempt

- **WHEN** a transaction was pushed as `tx-<slug>`, rebased or amended since, and lands
- **THEN** no branch of that name is left on the remote

#### Scenario: Another added to it

- **WHEN** the remote `tx-<slug>` holds a commit this transaction never had
- **THEN** it stays, and the landing names it

### Requirement: What has landed leaves the tree where the repository asks

With `TX_CLEAR_ARCHIVE` at `1`, archiving a change on a transaction SHALL take out of the tree every archived change
`origin/<base>` already has. The commit that landed a change keeps its papers. Without it the archive SHALL stay as it is.

#### Scenario: The next change

- **WHEN** a repository asks for it and a change is archived on a transaction
- **THEN** the archive holds that change, and those of the transactions parked under it, alone

#### Scenario: Not asked for

- **WHEN** a repository does not ask
- **THEN** archiving removes nothing

### Requirement: The call for a transaction comes with the change

On the base, at the place a landing left and on a parked transaction, the start of a session SHALL NOT ask for a
transaction: the refusal of its first edit or commit there SHALL. Opening a transaction on the base SHALL name the parked
ones that have not landed.

#### Scenario: A session that changes nothing

- **WHEN** a session starts on the base and only reads
- **THEN** tx says nothing to it

#### Scenario: A session about to change a file

- **WHEN** a session on the base edits a tracked file
- **THEN** the edit is refused, and the refusal names `/tx:open`

#### Scenario: Parked and forgotten

- **WHEN** a transaction is opened on the base while others are parked
- **THEN** the opening names them

### Requirement: A transaction is checked before it is published

Where the repository has the seeded workflow, landing and parking SHALL make its two checks on the committed tree against
`origin/<base>` before anything is pushed, and SHALL refuse with what failed. A pull request opened after both passed
SHALL say so in its body until it is merged. Where a check cannot be made for want of `npx`, the transaction SHALL be published without
that word.

#### Scenario: A specification that does not validate

- **WHEN** a transaction that breaks a specification or a document's form is closed
- **THEN** the closing refuses with the finding, and neither a branch nor a pull request appears

#### Scenario: A repository without the workflow

- **WHEN** a transaction is closed where the workflow file is not in the tree
- **THEN** it is published unchecked, as before

### Requirement: The commit guard speaks of what it can tell

The guard on commits SHALL judge a commit by the directory the command writes out: the session's, one a `cd` or a `-C`
before it names. Where the shell would have to work the directory out, or nothing is there, the commit SHALL pass.

#### Scenario: A written path

- **WHEN** a command is `cd <the base's checkout> && git commit`
- **THEN** the commit is refused, and `cd <a transaction's checkout> && git commit` is not

#### Scenario: A path only the shell knows

- **WHEN** a command is `cd "$(mktemp -d)" && git commit`
- **THEN** the guard is silent
