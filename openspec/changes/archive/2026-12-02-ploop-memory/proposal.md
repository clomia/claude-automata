# ploop-memory

## Why

몇 주씩 도는 loop에서 main의 context는 compaction마다 요약으로 줄어든다. loop가 그 너머로 들고 가야
하는 것 — 진행 상태, 전략, 발견, mission 수행용 코드, 큰 조사 문서와 참고 자료 — 을 둘 자리가 ploop에
없다. 유일한 작업기억 파일인 candidates queue는 승격 대기열이라 그 형태에 맞지 않고, 실사용에서 agent는
gitignored 문서·script·SQLite를 제각각 만들어 써 왔다(owner 관측, 2026-12). 그 자리는 기계가 모르는
자리라 compaction 뒤 주소가 유실된다. candidates 자체도 system temp에 있어 재부팅·temp 청소에 사라진다 —
수 주짜리 loop보다 수명이 짧다.

## What Changes

- **loop마다 memory directory 하나** — data dir 아래 `{session}_memory/`. repo 밖이고 재부팅을 넘는다.
  형태는 main이 정한다(문서·코드·자료·query할 수 있는 저장소). 기계는 그 안을 읽지도 고치지도 지우지도
  않는다.
- **주소는 기계가 배달한다** — launch turn, compaction 재정박, 매 정지(directive·hold)에 한 문구로,
  queue 주소 앞에.
- **candidates queue는 memory 안의 파일이 된다** (**BREAKING**: 경로 이동). 대기열 계약 — 주소 배달,
  advisor 조건부 라인, 종료 drain, launch reset — 은 그대로다. 돌고 있는 loop의 queue는 다음 정지에서
  memory로 옮겨진다.
- relaunch는 memory를 지우지 않는다(queue만 비운다).
- launch rules에 memory 규칙 한 줄. docent가 memory를 기록 표면에 싣는다.
- 기억 정본(root MEMORY.md)의 model이 memory를 작업기억으로 규정한다.

## Capabilities

### New Capabilities

- `ploop-memory`: loop의 memory — 자리, 수명, 주소 배달.

### Modified Capabilities

- `ploop-docent`: resolver가 출력하는 기록 경로에 memory 추가.

## Impact

- `plugins/ploop/`: `src/state.py`(`memory_path`·`candidates_path` 이동·`adopt_memory`),
  `src/prompt.py`(`format_memory_notice` — launch notice·재정박·directive·hold), `src/main.py`(launch·stop의
  memory 생성과 수렴), `src/docent.py`, skills(launch·docent), ARCHITECTURE.md(Glossary·상태 표·결정 21·26·
  27·수용한 한계), tests. Version 0.58.0 → 0.59.0.
- root `MEMORY.md`: 기억 model.
- 후속(이 transaction 밖): compaction 직전의 memory 정비, 재조정(rebalance)이 이 memory를 전제한다.
