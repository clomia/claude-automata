# Tasks

## 1. 사람의 turn

- [x] 1.1 `hooks/gauge.ts` — 사람이 연 turn에 marker. 검증: marker 이름과 module이 하나임을 묶는 test, 엔진 타입에 대한 type check.
- [x] 1.2 `main.py`·`state.py` — 사람의 turn을 지나 보내고 물음을 미룬다. 검증: 대화·event·침묵·깨울 것 없음을 한 줄기로 도는
  test, `uv run pytest -q`와 `uv run ruff check`.
- [x] 1.3 `ARCHITECTURE.md` — 결정 30과 15·19·28의 접점, 상태 표, Hooks 표, risk 6, file map. 검증: "gauge 하나"를 전제한 문장을
  grep으로 훑는다.
- [x] 1.4 `docs/research/turn-origin-2026.md` — 누가 turn을 열었는지 무엇이 말해 주는가. 검증: docs form check.
- [x] 1.5 version 0.76.0 — `plugin.json`·`pyproject.toml`·`uv.lock`.

## 2. 통합 확인

- [x] 2.1 실제 Claude Code의 대화형 session(답은 local stub API, 30분은 60초로 줄인 사본)에서 launch·사람의 물음·event·침묵을
  지나며 request 수와 화면의 마지막 줄을 본다. 검증: tool을 쓴 물음 2(물음의 답까지), 화면의 마지막은 답, 침묵 뒤 hold 하나.
