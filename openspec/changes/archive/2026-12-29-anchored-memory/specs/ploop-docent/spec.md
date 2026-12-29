## MODIFIED Requirements

### Requirement: Resolver 출력 내용

resolver는 session마다 active 여부(`{session}_active` marker), ledger의 phase·round ordinal(`round` field)·감사
수(advice_history 길이)·round_start_line, 최근 활동 시각(기록과 transcript 통산 최신 mtime — loop 상태 파일은 정지에만 움직이므로
transcript가 생존 신호다), anchor의 첫 산문 줄(최상단 frontmatter block은 건너뛴다), 기록 파일 경로(anchor·loop.log·audit history·round
slice·ledger·memory·candidates)를 출력해야 한다(SHALL). 정렬은 active 우선, 그 안에서 최근 활동 순이어야 하며(MUST), 출력은 English여야
한다(MUST).

#### Scenario: active와 converged loop 병렬 열거

- **WHEN** 이 directory에서 launch된 active loop 하나와 converged loop 하나가 data dir에 있을 때 resolver를 실행하면
- **THEN** 두 session이 모두 출력되고 active가 먼저 오며, 각각 phase·round ordinal·감사 수가 표기된다

#### Scenario: frontmatter로 여는 anchor

- **WHEN** anchor가 최상단 `---` frontmatter block(`deadline:`·`end:`)으로 열린 session을 열거하면
- **THEN** anchor head는 `---`가 아니라 그 block 뒤의 첫 줄이다

#### Scenario: memory가 기록 표면에 있다

- **WHEN** 이 directory에서 launch된 loop이 있을 때 resolver를 실행하면
- **THEN** 그 session의 memory 경로 — ploop의 directory, 또는 anchor가 이름 지은 곳 — 가 담긴 양(또는 부재·비어있음)과 함께 출력된다
