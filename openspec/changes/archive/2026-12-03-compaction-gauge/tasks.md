# Tasks — compaction-gauge

## 1. gauge

- [x] 1.1 `hooks/gauge.ts`, `hooks/hooks.json`의 `modules`, `tsconfig.json`
- [x] 1.2 type check(`claude plugin validate --strict`, dependency 없는 사본에서)

## 2. hook 쪽

- [x] 2.1 표시의 의미를 적는 주석(`main.py`, `state.py`), binding test, version 0.65.0 → 0.66.0
- [x] 2.2 PreCompact entry가 loop agent의 표시도 확정한다(수동·idle compaction은 거둔다) + test

## 3. 실측

- [x] 3.1 gauge를 실은 loop: main·subagent의 첫 cycle 지시가 요약 계산 시작보다 앞선다(row 순서)
- [x] 3.2 gauge가 매 step throw하는 사본: loop 정상, 지시는 관측으로

## 4. 문서

- [x] 4.1 결정 28, 상태·hook 표, 기술 risk 6, 파일 map, research 문서

## 5. Verification

- [x] 5.1 ploop·root `pytest`, `ruff`, `openspec validate --strict`
