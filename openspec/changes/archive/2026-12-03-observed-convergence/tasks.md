# Tasks — observed-convergence

## 1. init

- [x] 1.1 `cli.update`·`observe`: init이 바꿀 것이 없는 repository를 기록, 채택했으나 다른 repository에 한 줄, tests
- [x] 1.2 `settings.merged`: marketplace entry의 다른 key 보존, `settings.adopted`, test
- [x] 1.3 root version 0.13.0 → 0.14.0

## 2. 문서

- [x] 2.1 `INSTALL.md`, `ARCHITECTURE.md`

## 3. Verification

- [x] 3.1 격리된 config의 실제 CLI: init으로 수렴한 repository의 checkout에서 기록을 지우고 `update` — 기록이
      돌아오고 checkout은 byte 단위로 같다; settings를 한 key 어긋나게 하면 기록하지 않고 init을 가리킨다
- [x] 3.2 root `pytest`·`ruff`, `openspec validate --strict`
