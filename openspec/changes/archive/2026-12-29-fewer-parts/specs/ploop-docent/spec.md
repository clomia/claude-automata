## ADDED Requirements

### Requirement: Launch는 제 directory를 적는다

launch hook은 loop을 arm할 때 launch project directory(`CLAUDE_PROJECT_DIR` env → event
cwd → process cwd)를 `{session}_project`에 기록해야 한다(SHALL). round state 정리는 이 기록을 지워서는 안 된다(MUST NOT).

#### Scenario: launch가 출처를 기록한다

- **WHEN** `/ploop:launch`가 loop을 arm하면
- **THEN** `{session}_project`에 launch directory가 기록된다

### Requirement: 적힌 directory가 loop의 귀속이다

session은 launch provenance 기록(`{session}_project`)이 해석된 path와 같을 때만 이 directory의 것이다(SHALL). 기록이 없거나 읽을 수 없는
session은 노출해서는 안 되고(MUST NOT) 숨김 개수로만 고지되며, 한 session의 손상이 목록 전체를 죽여서는 안 된다(MUST NOT).

#### Scenario: 다른 곳에서 launch된 loop

- **WHEN** session의 provenance 기록이 타 directory를 가리키면
- **THEN** 그 session은 출력에 없고 숨김 개수에 계수된다

#### Scenario: 기록을 읽을 수 없다

- **WHEN** 한 session의 provenance 기록이 없거나 손상되어 있으면
- **THEN** 그 session만 숨고 나머지는 그대로 나열된다

## MODIFIED Requirements

### Requirement: Resolver는 호출 project의 loop만 열거한다

`docent` console script는 data dir의 `{session}_anchor.md` glob으로 loop들을 발견하되, 호출 project directory에서 launch된
것으로 판정된 session("적힌 directory가 loop의 귀속이다")만 출력해야 한다(MUST). 그 밖 — 타 directory launch·판정 불가 — 은 출력해서는 안
되며(MUST NOT), 숨긴 개수를 내용 없는 1행으로 고지해야 한다(SHALL — 무언의 절삭 금지). `--exclude-converged` flag가 주어지면 phase가 converged인
session을 추가로 제외하고 제외 개수를 1행 고지해야 한다(SHALL).

#### Scenario: loop 없음

- **WHEN** data dir에 anchor가 하나도 없을 때 resolver를 실행하면
- **THEN** loop가 없다는 English 메시지와 함께 정상 종료한다(exit 0)

#### Scenario: 타 directory에서 launch된 loop은 노출되지 않는다

- **WHEN** 타 directory에서 launch된 session만 data dir에 있을 때 resolver를 실행하면
- **THEN** 그 session의 anchor 내용·기록 경로는 출력에 없고, 이 project에 loop이 없다는 메시지와 숨김 개수만 출력된다

#### Scenario: 완료 loop 제외 flag

- **WHEN** 이 directory의 advising loop과 converged loop이 있는 상태에서 `--exclude-converged`로 실행하면
- **THEN** converged loop은 출력에서 빠지고 제외 개수가 1행 고지된다

## REMOVED Requirements

### Requirement: Launch provenance 기록

**Reason**: 옛 loop의 backfill 없이 다시 세웠다 — "Launch는 제 directory를 적는다".
**Migration**: None.

### Requirement: Launch directory 판정

**Reason**: 기록 하나로 판정한다 — "적힌 directory가 loop의 귀속이다".
**Migration**: None.
