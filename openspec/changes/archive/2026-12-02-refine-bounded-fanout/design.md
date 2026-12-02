# Design — refine-bounded-fanout

## Context

동기는 proposal.md의 Why. 설계를 구속하는 현재 상태:

- 두 workflow(`skills/code/workflow.js`·`skills/docs/workflow.js`)는 같은 골격이다 — Map/Census →
  Identify/Verify → Deliberate(비판·반박·합의) → Plan → Review → Refine → Apply. workflow script는 module을
  load할 수 없어(runtime 제약) 골격이 두 파일에 사본으로 있다.
- 2026-07-26 이전에는 `parallel()` 네 지점(sweep·비판·반박·검수)이 runtime 상한까지 fan-out했고(peak
  6~9), 5시간 window를 조기 소진해 run이 끊겼다. 그 commit이 네 지점을 `series()`로 바꿨다.
- agent 실패(`null`)는 `synod()`가 30분 간격 8회 재시도로 흡수하고, 끝내 안 되면 `halted`로 run을
  접는다. 산출물은 Agora(disk)에 있어 재개는 runtime cache와 Agora 두 층이다.
- runtime(공식 문서 2026-12): 동시 agent 상한 16(`CLAUDE_CODE_WORKFLOW_MAX_CONCURRENT_AGENTS`로 조정 —
  user env라 plugin이 줄 수 없다), usage limit에 닿은 agent는 실패 대신 reset까지 대기(run당 2회까지,
  3회째는 실패), 재개 시 `parallel()` task가 agent를 여러 번 불러도 완료분은 cache에서 돌아온다
  (2.1.305+).

## Goals / Non-Goals

**Goals:**

- run의 wall-clock을 지배하는 fan-out 구간(영역 수 × sweep, 계획 수 × 렌즈)을 줄인다.
- token throughput이 repository 크기와 무관하게 agent 하나의 고정 배수에 머문다.

**Non-Goals:**

- Apply 병렬화 — 계획들이 같은 tree를 고치고 순서에 의존한다. worktree 격리 + 병합은 표현 계층만
  만진다는 refine의 계약에 새 실패 방식(병합 충돌)을 들인다.
- 폭의 사용자 설정 — 인자·환경변수를 늘리지 않는다. 폭을 바꿀 근거가 실측되면 상수를 바꾼다.
- prompt·stage 구성·barrier 변경 — 실행 시점만 바뀐다.

## Decisions

### D1. 폭은 script가 lane 수로 묶는다

`lanes(tasks)`는 `parallel()`에 `min(WIDTH, tasks.length)`개의 lane만 넘기고, lane `k`는
`tasks[k], tasks[k+WIDTH], …`를 순서대로 돈다. 동시 agent 수는 lane 수를 넘을 수 없다.

- **대안 — runtime 상한에 맡기기**: 기본 16은 2026-07에 run을 끊은 그 burn rate고, 낮추는 env는 user
  scope라 plugin·init이 줄 수 없다(project settings에 쓰면 그 project의 모든 workflow를 묶는다).
- **대안 — chunk 단위 `parallel()`**: 폭은 같지만 chunk마다 가장 느린 task를 기다린다. sweep은 영역마다
  1~4회로 길이가 크게 갈려 대기가 크다.
- **대안 — 동적 pool(`Promise.all` + 공유 index)**: 처리량은 최선이지만 agent 호출 순서가 완료 시점에
  좌우된다. runtime의 재개 cache는 호출 순서를 따라 재생하므로 순서가 흔들리면 완료분이 다시 돈다.
  lane은 task의 lane 배정이 정적이라 호출 구조가 run마다 같다.

### D2. 폭은 4다

- 5시간 한도가 남은 plan(Pro·Max·Team — `docs/research/claude-usage-limits-2026.md`)에서 폭은 총량을
  늘리지 않고 소진 시점만 앞당긴다. runtime의 대기는 run당 2회까지라, 폭이 클수록 3회째 실패와
  `synod` 재시도 구간에 일찍 들어간다.
- 구독 처리량(429) 상향의 공식 근거는 없다(같은 문서). 일시 throttle은 자동 재시도되지만 폭에 비례해
  잦아진다.
- Apply가 직렬이라 폭을 키워도 run 전체는 그만큼 줄지 않는다 — fan-out 구간이 4배 빨라진 뒤에는
  Apply와 단일 agent stage가 지배한다.

### D3. 비판은 서로를 보지 않는다

직렬에서는 뒤 비판자가 앞 비판자의 기록을 읽을 수 있었다. 동시 실행에서는 못 읽는다 — 비판은 대상
영역의 발견을 읽는 임무이고(이전 stage 산출물), 비판끼리의 교차는 반박·합의 stage가 맡는다. prompt를
바꾸지 않는다.

### D4. 실패 격리는 lane 안의 try/catch다

`parallel()`은 throw한 thunk를 `null`로 접는다 — lane 하나가 통째로 죽으면 그 lane의 남은 task가
사라진다. task 단위로 잡아 `null`을 남기고 lane은 계속 돈다(`series`의 계약 그대로).

### D5. test는 script를 재생한다

source-text 단언(금지 token 부재)은 "동시에 돌되 폭을 넘지 않는다"를 말할 수 없다. Node로 실제 script를
stub runtime(`agent`·`parallel`·`phase`·`log`) 위에서 재생해 peak 동시성과 Apply 구간의 동시성을 잰다.
Node는 tx가 이미 요구하는 runtime이고 CI runner에 있다 — 없으면 test는 skip이 아니라 실패한다(조용한
무검증 방지).

## Risks / Trade-offs

- [5시간 한도 plan에서 window를 4배 빨리 소진] → 실패가 아니라 대기다(runtime 대기 2회 + `synod` 재시도
  4시간). 끝내 안 되면 `interrupted`로 접고 Agora가 재개 지점이다 — 직렬 때와 같은 경로.
- [동시 agent들이 각자 repomix를 돌려 CPU·disk 경합] → 출력은 각자의 Agora라 충돌은 없다. 느려질 뿐이다.
- [재개 cache가 lane 구조에서 어긋날 가능성] → 어긋나도 Agora가 있어 agent는 자기 기록에서 이어간다.
  비용은 재실행 token이지 결과 손실이 아니다.
- [폭 4의 실제 소요 시간은 미실측] → description에서 시간 추정을 걷어 거짓 주장을 남기지 않는다.
