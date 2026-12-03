# Tasks — machine-record

## 1. init

- [x] 1.1 `settings.requirements`·`REFUSED`, 그것을 적용하는 `merged`
- [x] 1.2 `cli.record_convergence`(machine의 기록), `update`가 repository 밖에서도 기록, `observe`는 말만; `home` 삭제
- [x] 1.3 tests: 기록의 형태, update의 세 자리, plugin과의 판정 binding(실제 기록 파일, 표본 13)
- [x] 1.4 root version 0.14.0 → 0.15.0

## 2. version-up

- [x] 2.1 `repository`(최상위)·`satisfies`·`unconverged`, 문구, tests
- [x] 2.2 version 0.7.0 → 0.8.0

## 3. 문서

- [x] 3.1 `INSTALL.md`, `ARCHITECTURE.md`

## 4. Verification

- [x] 4.1 실제 checkout과 실제 CLI, scratch 기록: 기록 없음 → 채택한 checkout 전부 안내; repository 밖의 `update`
      뒤 → 이 repository·새 clone·linked worktree 조용, key 하나 어긋난 clone만 안내; `update`의 두 줄; 종전
      형식의 기록 → 기록 없음
- [x] 4.2 다섯 project의 `pytest`·`ruff`, `openspec validate --strict`
