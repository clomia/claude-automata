# Tasks — heartbeat-prompt-standdown

## 1. ploop

- [x] 1.1 `bin/ploop-hook`: heartbeat가 1분씩 자며 대체를 보면 무음 exit 0, interval guard(D5). wrapper test가 가짜 `uv`와
      가짜 `sleep`으로 세 scenario(대체·유지·읽지 못함)를 확인한다(`pytest`)
- [x] 1.2 정본: 결정 19, 상태 표·hook 표의 heartbeat 행, 파일 트리의 wrapper 행 — 읽어서 이 형태와 이유가 실려 있는지 확인
- [x] 1.3 version 0.72.0 → 0.73.0 (`pyproject.toml`·`plugin.json`·`uv.lock`) — 세 곳이 같은지 확인

## 2. Verification

- [x] 2.1 실제 wrapper(진짜 uv·python·sleep, interval만 줄인 사본): 먼저 arm한 timer는 다음 arm 뒤 1분 안에 출력 없이
      exit 0 하고, 나중 timer는 interval 뒤 exit 2와 heartbeat notice로 끝난다
- [x] 2.2 `plugins/ploop`의 `pytest`·`ruff`, root `pytest`, `openspec validate --strict`
