# refine-bounded-fanout

## Why

refine workflow는 2026-07-26부터 agent를 한 번에 하나씩만 돌린다. 근거는 둘이었다 — runtime의 동시성
상한(min(16, cores−2))을 script가 낮출 수 없다는 판단, 그리고 usage limit에 닿은 agent가 그대로 실패해
run이 끊기던 harness 거동. 그 대가로 run 하나가 70~80시간이 되었고(owner 관측, 2026-12) workflow는
사실상 쓰이지 않는다.

두 전제가 모두 소멸했다. workflow runtime은 usage limit에서 agent를 실패시키지 않고 reset까지 기다렸다
이어가며(2.1.271+), verified Ultra 계정에는 5시간 한도가 없다(2026-10-30). 폭도 script가 스스로 묶을 수
있다 — `parallel()`에 폭만큼의 lane만 넘기면 runtime 상한과 무관하게 동시 agent 수가 고정된다.

## What Changes

- 한 stage 안에서 서로의 산출물을 읽지 않는 agent — 영역별 sweep(code의 Identify, docs의 Verify), 비판,
  반박, 계획×렌즈 검수 — 를 **최대 4개**까지 동시에 돌린다. stage 사이의 barrier는 그대로다.
- Apply는 직렬 그대로다 — 계획 하나가 다음 계획이 읽는 tree를 바꾼다.
- skill description의 소요 시간 추정(`6-30h`)을 걷는다 — 직렬 실측(70~80h)과 어긋났고, 새 폭에서의 실측은
  아직 없다.
- 직렬을 고정하던 source-text test를, 실제 script를 stub runtime으로 재생해 동시성을 재는 test로 바꾼다.

## Capabilities

### New Capabilities

- `refine-concurrency`: refine workflow가 agent를 동시에 돌리는 범위와 폭.

### Modified Capabilities

(없음)

## Impact

- `plugins/refine/skills/code/workflow.js`·`skills/docs/workflow.js`: `series` → 폭 4의 `lanes`.
- `plugins/refine/skills/code/SKILL.md`·`skills/docs/SKILL.md`: description의 시간 추정 제거.
- `plugins/refine/tests/`: `test_serial_spawn.py` 삭제, `test_concurrency.py` 신설(Node로 재생 — tx가
  이미 요구하는 runtime).
- Version 0.15.1 → 0.16.0 (`plugin.json`·`pyproject.toml`·`uv.lock`).
- root `ARCHITECTURE.md` 결정 기록 1항, `docs/research/claude-usage-limits-2026.md`(공식 근거 실측).
