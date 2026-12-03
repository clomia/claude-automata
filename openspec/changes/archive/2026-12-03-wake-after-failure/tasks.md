# Tasks — wake-after-failure

## 1. ploop

- [x] 1.1 `hooks.json`: heartbeat를 StopFailure에도, test(등록과 실패 event의 arm)
- [x] 1.2 docstring·정본(결정 12·15·16·19·25, risk 1, hook 표)
- [x] 1.3 version 0.71.0 → 0.72.0

## 2. Verification

- [x] 2.1 실제 session(2.1.335, 닿지 않는 endpoint, 간격을 줄인 사본): launch한 loop에서 실패한 turn이 timer를
      남기고, 그 wake의 실패가 다음 timer를 남긴다
- [x] 2.2 `plugins/ploop`의 `pytest`·`ruff`, `openspec validate --strict`
