# Tasks

## 1. 침묵 뒤의 물음

- [x] 1.1 `hooks/gauge.ts` — main의 request마다 표시를 남긴다. 검증: 표시 이름을 묶는 test, 엔진 타입에 대한 type check.
- [x] 1.2 `main.py`·`state.py` — 쉴 수 있는 정지를 지나 보내고 물음을 침묵 뒤로 미룬다. 검증: 일·event·침묵·재개를 한 줄기로 도는
  test와 도는 turn의 test, `uv run pytest -q`와 `uv run ruff check`.
- [x] 1.3 `ARCHITECTURE.md` — 결정 30과 15의 접점, 핵심 loop 그림, 상태 표, Hooks 표, risk 6, 한계, file map. 검증: 사람의 turn을
  전제한 문장을 grep으로 훑는다.
- [x] 1.4 `docs/research/turn-under-way-2026.md` — 검증: docs form check.
- [x] 1.5 version 0.77.0 — `plugin.json`·`pyproject.toml`·`uv.lock`.

## 2. 통합 확인

- [x] 2.1 실제 Claude Code의 대화형 session(답은 local stub API)에서 잇달아 온 event 셋, 대기를 가로지르는 turn, 다른 hook이
  막은 정지, 끊긴 turn, session recap, `/ploop:on`, 죽은 monitor를 0.76.1과 견줘 본다. 줄이지 않은 대기를 한 번 잰다.
