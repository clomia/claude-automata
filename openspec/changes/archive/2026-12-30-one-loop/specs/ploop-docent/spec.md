## ADDED Requirements

### Requirement: 여기서 launch된 loop만 열거한다

resolver는 data dir의 `{session}_anchor.md` glob으로 loop들을 발견하되, 호출 project directory에서 launch된
것으로 판정된 session("적힌 directory가 loop의 귀속이다")만 출력해야 한다(MUST). 그 밖 — 타 directory launch·판정 불가 — 은 출력해서는 안
되며(MUST NOT), 숨긴 개수를 내용 없는 1행으로 고지해야 한다(SHALL — 무언의 절삭 금지).

#### Scenario: loop 없음

- **WHEN** data dir에 anchor가 하나도 없을 때 resolver를 실행하면
- **THEN** loop가 없다는 English 메시지와 함께 정상 종료한다(exit 0)

#### Scenario: 타 directory에서 launch된 loop은 노출되지 않는다

- **WHEN** 타 directory에서 launch된 session만 data dir에 있을 때 resolver를 실행하면
- **THEN** 그 session의 anchor 내용·기록 경로는 출력에 없고, 이 project에 loop이 없다는 메시지와 숨김 개수만 출력된다

### Requirement: loop마다 상태와 기록의 자리를 낸다

resolver는 session마다 active 여부(`{session}_active` marker), 최근 활동 시각(기록과 transcript 통산 최신 mtime — loop 상태 파일은 정지에만 움직이므로
transcript가 생존 신호다), anchor의 첫 산문 줄(최상단 frontmatter block은 건너뛴다), 기록 파일 경로(anchor·loop.log·memory·candidates)를 출력해야 한다(SHALL). 정렬은 active 우선, 그 안에서 최근 활동 순이어야 하며(MUST), 출력은 English여야
한다(MUST).

#### Scenario: 도는 loop와 멈춘 loop

- **WHEN** 이 directory에서 launch된 active loop 하나와 멈춘 loop 하나가 data dir에 있을 때 resolver를 실행하면
- **THEN** 두 session이 모두 출력되고 active가 먼저 온다

#### Scenario: frontmatter로 여는 anchor

- **WHEN** anchor가 최상단 `---` frontmatter block(`memory:`·`inbox:`)으로 열린 session을 열거하면
- **THEN** anchor head는 `---`가 아니라 그 block 뒤의 첫 줄이다

#### Scenario: memory가 기록 표면에 있다

- **WHEN** 이 directory에서 launch된 loop이 있을 때 resolver를 실행하면
- **THEN** 그 session의 memory 경로 — ploop의 directory, 또는 anchor가 이름 지은 곳 — 가 담긴 양(또는 부재·비어있음)과 함께 출력된다

## MODIFIED Requirements

### Requirement: Launch는 제 directory를 적는다

launch hook은 loop을 arm할 때 launch project directory(`CLAUDE_PROJECT_DIR` env → event
cwd → process cwd)를 `{session}_project`에 기록해야 한다(SHALL). launch의 표시 정리는 이 기록을 지워서는 안 된다(MUST NOT).

#### Scenario: launch가 출처를 기록한다

- **WHEN** `/ploop:launch`가 loop을 arm하면
- **THEN** `{session}_project`에 launch directory가 기록된다

## REMOVED Requirements

### Requirement: Resolver는 호출 project의 loop만 열거한다

**Reason**: 인증된 완수라는 상태가 없다.

**Migration**: "여기서 launch된 loop만 열거한다"

### Requirement: Resolver 출력 내용

**Reason**: 감사와 round가 없다.

**Migration**: "loop마다 상태와 기록의 자리를 낸다"
