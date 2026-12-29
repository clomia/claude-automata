# ploop-docent Specification

## Purpose
loop의 기록을 loop 밖에서 읽는 표면의 계약 — docent resolver가 호출 project의 loop들을 찾아 그 상태와 기록
경로를 내고, `/ploop:docent` skill이 그것을 해설한다. 무엇을 보이고 무엇을 숨기는지, 그리고 아무것도 바꾸지
않음을 고정한다.

## Requirements

### Requirement: Data dir 해석 체인

resolver는 data dir를 `--data-dir` flag → `CLAUDE_PLUGIN_DATA` env → Claude directory의
`plugins/data/ploop-*` glob 순으로 해석해야 한다(SHALL). Claude directory는 `CLAUDE_CONFIG_DIR`이고, 없으면
`~/.claude`다. 빈 문자열 flag·env는 미설정으로 취급해야 한다(MUST).

#### Scenario: 빈 flag는 env로 fallback

- **WHEN** `--data-dir ""`와 유효한 `CLAUDE_PLUGIN_DATA` env로 resolver를 실행하면
- **THEN** env가 가리키는 data dir가 사용된다

### Requirement: Transcript 해석

resolver는 session마다 main transcript를 Claude directory(`CLAUDE_CONFIG_DIR`, 없으면 `~/.claude`)의
`projects/*/{session}.jsonl` glob으로 찾아 그 절대 경로와 worker 기록 위치(`{project
dir}/{session}/subagents/agent-*.jsonl`)를 출력해야 한다(SHALL). transcript를 찾지 못하면 그 사실을, subagents
dir가 없으면 부재를 명시해야 한다(MUST).

#### Scenario: transcript 존재

- **WHEN** session의 transcript가 Claude directory의 `projects/` 아래에 존재하면
- **THEN** 그 절대 경로와 `{session}/subagents` worker 기록 경로(부재 시 absent 표기)가 출력된다

#### Scenario: 옮겨진 Claude directory

- **WHEN** `CLAUDE_CONFIG_DIR`이 다른 directory를 가리키면
- **THEN** transcript는 그 directory의 `projects/` 아래에서 찾아진다

### Requirement: Read-only 보증

resolver는 어떤 파일도 생성·수정·삭제해서는 안 된다(MUST NOT).

#### Scenario: 실행 전후 무변화

- **WHEN** 기록이 있는 data dir에 resolver를 실행하면
- **THEN** 실행 전후 data dir의 파일 목록과 내용이 동일하다

### Requirement: Docent skill 표면

`/ploop:docent` skill이 존재해야 하며(SHALL), resolver 호출 지시를 포함해야 한다(MUST). skill은
hook 등록 없이 동작해야 하고(MUST — hooks.json에 docent 항목이 없다), loop 상태를 변이하는 지시를
포함해서는 안 되며(MUST NOT), `disable-model-invocation: true`여야 한다(MUST) — loop session이
스스로 docent 교리를 주입해 orchestrator 정체성과 충돌하는 것을 막는다.

#### Scenario: 교리 주입

- **WHEN** 사용자가 별도 session에서 `/ploop:docent`를 호출하면
- **THEN** docent 교리와 resolver 사용법이 주입되고 ploop의 어떤 hook도 fire하지 않는다

### Requirement: Launch provenance 기록

launch hook은 loop을 arm할 때 launch project directory(`CLAUDE_PROJECT_DIR` env → event
cwd → process cwd)를 `{session}_project`에 기록해야 한다(SHALL). Stop hook은 active
loop에 기록이 없으면 같은 규칙의 값으로 backfill해야 한다(SHALL — 기록 도입 이전에 launch된
fleet의 수렴 경로). round state 정리는 이 기록을 지워서는 안 된다(MUST NOT).

#### Scenario: launch가 출처를 기록한다

- **WHEN** `/ploop:launch`가 loop을 arm하면
- **THEN** `{session}_project`에 launch directory가 기록된다

#### Scenario: 기존 loop은 다음 정지에서 수렴한다

- **WHEN** 기록 없는 active loop의 session에서 Stop hook이 실행되면
- **THEN** gate 통과 여부와 무관하게 기록이 생성된다

### Requirement: Resolver는 호출 project의 loop만 열거한다

`docent` console script는 data dir의 `{session}_anchor.md` glob으로 loop들을 발견하되, 호출 project directory에서 launch된
것으로 판정된 session(Launch directory 판정 requirement)만 출력해야 한다(MUST). 그 밖 — 타 directory launch·판정 불가 — 은 출력해서는 안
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

### Requirement: Launch directory 판정

session의 launch directory 판정은 launch provenance 기록(`{session}_project`)이 있으면 그 값과 해석된 path의 일치이고(SHALL — 기록이
transcript보다 우선한다(MUST)), 기록이 없으면 transcript 부모 directory 이름과 해석된 path의 관측 encoding 대응이 fallback이다(SHALL — 대응은
encoding 규칙의 변형을 관용해야 한다(MUST — ASCII 영숫자는 대소문자 무시 동일성, 그 외 문자는 `-` 또는 동일성, 길이 일치)). 기록도 transcript도 없어 판정이
불가능한 session은 노출해서는 안 된다(MUST NOT — 숨김 개수로만 고지된다). 손상되어 읽을 수 없는 provenance 기록은 기록 부재로 강등되어야 한다(MUST — 한
session의 손상이 목록 전체를 죽여서는 안 된다).

#### Scenario: 기록이 transcript보다 우선한다

- **WHEN** session의 provenance 기록이 타 directory를 가리키고 transcript는 이 directory 이름 아래 있으면
- **THEN** 그 session은 노출되지 않는다

#### Scenario: 기록 없는 legacy는 transcript로 판정된다

- **WHEN** provenance 기록이 없는 session의 transcript가 이 directory 이름 아래 있으면
- **THEN** 그 session은 나열된다

#### Scenario: encoding 변형 관용

- **WHEN** project path가 비영숫자 문자를 포함하고 transcript 부모 이름이 그 문자를 `-`로 치환한 형태이면
- **THEN** 그 session은 이 directory에 귀속 판정된다

#### Scenario: 판정 불가는 노출되지 않는다

- **WHEN** provenance 기록도 transcript도 없는 session이 있으면
- **THEN** 그 session은 출력에 없고 숨김 개수에 계수된다

### Requirement: 호출 project directory의 해석

resolver는 호출 project directory를 `--project-dir` flag → `CLAUDE_PROJECT_DIR` env → process cwd 순으로 해석해야
하며(SHALL), 빈 문자열 flag·env는 미설정으로 취급해야 한다(MUST). docent skill은 resolver 호출에 `--project-dir
"${CLAUDE_PROJECT_DIR}"`를 관통시켜야 한다(SHALL) — Bash 환경에는 CLAUDE_* 변수가 주입되지 않으므로(실측 2026-07, v2.1.216) skill 본문
placeholder 치환이 유일한 전달 lane이다.

#### Scenario: 빈 flag는 미설정이다

- **WHEN** `--project-dir ""`로 호출되고 `CLAUDE_PROJECT_DIR`이 설정돼 있으면
- **THEN** resolver는 env의 path를 호출 project directory로 쓴다
