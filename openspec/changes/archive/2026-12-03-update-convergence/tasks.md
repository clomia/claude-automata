# Tasks — update-convergence

## 1. init

- [x] 1.1 수렴 기록(`cli.record_convergence`), 수렴하지 못한 실행은 기록하지 않음, tests
- [x] 1.2 Python 판정(`provision.ensure_python`: runner의 청을 그대로 묻고, pre-release면 설치 후 다시 봄), tests
- [x] 1.3 발행이 끝난 plugin의 회수: uninstall(`plugins.retire`)과 settings의 옛 key 삭제, tests

## 2. version-up

- [x] 2.1 `session_plugins`·`unconverged`·수렴 안내, update 안내가 먼저, tests
- [x] 2.2 `/version-up:converge`: skill(inert), UserPromptExpansion entry, runner의 차단 분기, test
- [x] 2.3 manifest 설명, version 0.4.0 → 0.5.0
- [x] 2.4 이름 변경: `plugins/version-up`, runner, manifest·dependent 셋의 `dependencies`, CI matrix

## 3. 문서

- [x] 3.1 `INSTALL.md`, ARCHITECTURE.md, 기록 경로의 binding test, root version 0.8.0 → 0.9.0

## 4. Verification

- [x] 4.1 이 machine의 실제 설치 기록으로: 기록 없음 → 안내, 변경 이전 기록 → 안내, 이후 기록 → 무음
- [x] 4.2 격리된 config에서 이름 변경의 이전: dependent update가 새 이름을 들이고, 옛 이름은 load 실패로 남고, uninstall이 거둔다
- [x] 4.3 다섯 project의 `pytest`, `ruff`, `openspec validate --strict`
