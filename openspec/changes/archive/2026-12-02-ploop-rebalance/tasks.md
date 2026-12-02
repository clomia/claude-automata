# Tasks — ploop-rebalance

## 1. ploop

- [x] 1.1 `prompt.py`: `format_rebalance_brief`·`self_audit`, `format_anchor_notice`·`format_hold`·
      `format_directive`의 amended 문구
- [x] 1.2 `state.py`: `amend_token_path`·`amended_path`(launch reset에 포함)
- [x] 1.3 `main.py`: `rebalance_command`·`amend_anchor`·`awaits_background`·`command_text`, `stop`(권한 회수와
      amended 전달)·`reanchor`
- [x] 1.4 skill `rebalance`, `hooks.json`·`__main__.py`·`bin/ploop-hook`(uv 부재 차단)
- [x] 1.5 Tests + version 0.61.0 → 0.62.0

## 2. Canon

- [x] 2.1 `plugins/ploop/ARCHITECTURE.md`: 결정 29, Glossary, 정박 절, 결정 26, 상태 표, Hooks 표, 파일 map
- [x] 2.2 README.md·README.ko.md와 site 두 page의 command 목록

## 3. Verification

- [x] 3.1 ploop `pytest` + `ruff` green, `openspec validate --strict` green
- [x] 3.2 live: `--plugin-dir`로 실은 session(own-end loop)에서 focus를 준 `/ploop:rebalance` → main이 기록을
      읽고 `amend-anchor`로 anchor를 개정하고 보고 → rebalance 밖의 call 거부 → 정지의 "amended anchor" →
      `/compact` 뒤 재정박의 대체 문구
