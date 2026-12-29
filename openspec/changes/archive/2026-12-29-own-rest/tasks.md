# Tasks

## 1. 실측 기록

- [x] 1.1 `docs/research/session-wake-sources-2026.md` — 무엇이 idle session을 깨우고 정지 입력이 무엇을 싣는지.
  검증: header(Date·Question·Method)와 자기완결, docs form check 규칙 통과.

## 2. 쉼

- [x] 2.1 `prompt.py` — frontmatter의 종류 판정(end·rest), own-rest의 launch notice와 hold 두 갈래. 검증: launch·재정박·
  정지 test가 문구를 보고, key 없는 anchor의 출력은 기존 test 그대로 통과한다.
- [x] 2.2 `main.py`·`state.py` — 물음 marker(정지가 세우고 main의 tool batch·`/ploop:on`·launch가 지운다), 쉴 수 있는가의
  판정, stop·heartbeat arm·launch·amend. 검증: `uv run pytest -q`와 `uv run ruff check`가 통과한다.
- [x] 2.3 `skills/define-purpose/SKILL.md` — 선택지 한 줄. 검증: 선언하는 때와 하지 않는 때가 함께 읽힌다.
- [x] 2.4 `ARCHITECTURE.md` — 결정 30과 그것이 닿는 자리(glossary·상태 표·Hooks 표·file map). 검증: 옛 어휘("매 정지를
  hold로", "모든 armed 정지")의 상충을 grep으로 훑는다.
- [x] 2.5 version 0.75.0 — `plugin.json`·`pyproject.toml`·`uv.lock`. 검증: 셋이 같다.

## 3. 통합 확인

- [x] 3.1 실제 Claude Code의 대화형 session(답은 local stub API)에서 launch·빈 event·일이 있는 event·사람의 말·죽은
  monitor의 request 수를 key 있는 anchor와 없는 anchor로 잰다. 검증: 빈 event와 사람의 말은 1, 일이 있는 event는 일 + 1,
  key 없는 anchor는 종전과 같은 수.
