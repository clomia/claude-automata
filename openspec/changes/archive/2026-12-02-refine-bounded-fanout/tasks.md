# Tasks — refine-bounded-fanout

## 1. Workflow

- [x] 1.1 `skills/code/workflow.js`: `series` → 폭 4의 `lanes`(Identify·비판·반박·Review), Apply 직렬 유지
- [x] 1.2 `skills/docs/workflow.js`: 같은 변경(Verify·비판·반박·Review)
- [x] 1.3 `skills/code/SKILL.md`·`skills/docs/SKILL.md`: description의 시간 추정 제거

## 2. Tests & version

- [x] 2.1 `tests/test_concurrency.py`: 두 script를 stub runtime으로 재생 — peak 동시성 4, Apply 구간 1,
      실패한 agent가 형제를 멈추지 않음. `test_serial_spawn.py` 삭제
- [x] 2.2 Version 0.15.1 → 0.16.0 (`plugin.json`·`pyproject.toml`·`uv.lock`)

## 3. Canon

- [x] 3.1 `docs/research/claude-usage-limits-2026.md`: 구독 한도·workflow 동시성 공식 근거
- [x] 3.2 root `ARCHITECTURE.md` 결정 기록: refine fan-out 폭의 근거

## 4. Verification

- [x] 4.1 refine `pytest` + `ruff` green, `openspec validate --strict` green
