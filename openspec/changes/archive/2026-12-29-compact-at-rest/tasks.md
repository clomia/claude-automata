# Tasks

## 1. 쉬는 자리의 compaction

- [x] 1.1 `main.py`·`prompt.py`·`state.py` — 권함, 부름, 거둠. 검증: 부름이 서는 경우와 거둬지는 경우를 한 줄기로 도는 test, 쉼 없는
  loop의 hold가 그대로인 test, `uv run pytest -q`와 `uv run ruff check`.
- [x] 1.2 `hooks/gauge.ts` — 70%의 수치와 실행. 검증: 표시 이름과 값을 묶는 test, 엔진 타입에 대한 type check.
- [x] 1.3 `ARCHITECTURE.md` — 결정 31, 상태 표, Hooks 표, 28의 접점, risk 6, file map. 검증: "gauge는 표시만"을 전제한 문장을 grep으로 훑는다.
- [x] 1.4 `docs/research/compaction-at-rest-2026.md` — 검증: docs form check.
- [x] 1.5 version 0.78.0.
- [x] 1.6 archive의 소비자 이름 — 검증: `git grep`.

## 2. 통합 확인

- [x] 2.1 실제 Claude Code의 대화형 session(답은 local stub API)에서 부르고 끝난 경우, 부른 뒤 tool을 쓴 경우, background에 일을 남긴
  경우, 부르지 않은 경우, compaction 도중의 event를 본다.
- [x] 2.2 문구가 가르는가: 지어낸 상황들을 경위를 모르는 agent에게 주고 답을 본다.
