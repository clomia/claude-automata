# Tasks — prepare-clears-the-environment

## 1. ploop

- [x] 1.1 `src/prompt.py`: `format_prepare_notice`가 환경 정리 → memory 최신화를 한 사실에서 차례로 말한다 — 읽어서
      순서·범위("your work")와, 종류의 열거가 없음을 확인
- [x] 1.2 `skills/prepare-compact/SKILL.md`의 description·notice, `README.ko.md`·`README.md`와 site(en·ko)의 한 줄,
      spec의 Purpose
- [x] 1.3 정본: 결정 28, hook 표의 prepare-compact 행, 한계 두 항, 파일 map — 읽어서 이 형태와 이유가 실려 있는지 확인
- [x] 1.4 `src/prompt.py`: `format_rebalance_brief`의 "Re-aim" 문단에서 재언과 열거를 지운다, 정본 결정 29가 따른다
- [x] 1.5 `agents/advisor.md`의 effort `high`, 정본의 tier 표
- [x] 1.6 version 0.73.0 → 0.74.0 (`pyproject.toml`·`plugin.json`·`uv.lock`) — 세 곳이 같은지 확인

## 2. refine

- [x] 2.1 `agents/synod.md`의 effort `high`, version 0.18.0 → 0.19.0 (`pyproject.toml`·`plugin.json`·`uv.lock`)

## 3. Verification

- [x] 3.1 네 plugin의 `pytest`·`ruff`, root `pytest`, `openspec validate --strict`
