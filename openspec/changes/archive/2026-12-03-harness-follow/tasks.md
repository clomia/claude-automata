# Tasks — harness-follow

## 1. ploop

- [x] 1.1 directive에서 `run_in_background=false` 제거, test
- [x] 1.2 launch 요구에서 thinking 제거, tests
- [x] 1.3 `awaits_background`가 `MCP task`를 붙듦, 문서화된 타입 전부의 판정 test
- [x] 1.4 runner fast path가 `CLAUDE_CODE_SESSION_ID`를 읽음, test; `command_text`는 문자열
- [x] 1.5 docent가 `CLAUDE_CONFIG_DIR`을 따름, tests
- [x] 1.6 launch rule, `ARCHITECTURE.md`
- [x] 1.7 version 0.69.0 → 0.70.0

## 2. init

- [x] 2.1 `PREREQUISITES`에서 `alwaysThinkingEnabled` 제거, test, `INSTALL.md`, 이 repository의 settings
- [x] 2.2 root version 0.11.0 → 0.12.0

## 3. Verification

- [x] 3.1 실제 loop(2.1.335): thinking key 없는 settings에서 launch가 서고, narrator·advisor가 background로 돌아
      loop가 advisor의 판정으로 끝난다
- [x] 3.2 다섯 project의 `pytest`·`ruff`, `openspec validate --strict`
