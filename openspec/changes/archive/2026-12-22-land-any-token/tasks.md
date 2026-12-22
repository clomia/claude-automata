# Tasks — land-any-token

## 1. tx

- [x] 1.1 `src/stack.py`: 거부된 rollup은 workflow run과 commit status의 row로 답한다(D1–D4), land가 읽지 못한 것을
      적는다(D5). test가 delta의 새 scenario들과, check run을 읽는 token에서 App check의 실패가 여전히 land를 막는 것을
      확인한다(`pytest`)
- [x] 1.2 `README.md` prerequisites: fine-grained token에 필요한 권한과 그 대가 — 읽어서 확인
- [x] 1.3 root `MEMORY.md`: land가 전 check를 판정한다는 문장에 예외 — 읽어서 확인
- [x] 1.4 version 0.22.2 → 0.23.0 (`pyproject.toml`·`plugin.json`·`uv.lock`) — 세 곳이 같은지 확인

## 2. Verification

- [x] 2.1 실제 GitHub의 head에서 두 읽기의 판정을 대조한다(이 repo의 land된 PR, 공개 repo 다섯의 열린 PR) — 다른 곳은
      App check run만 실패한 head와 승인을 기다리는 run뿐이다
- [x] 2.2 `plugins/tx`의 `pytest`·`ruff`, root `pytest`, `openspec validate --all --strict`
