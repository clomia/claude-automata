# tx-stack

## Why

tx branch가 병합될 때마다 CI가 돈다. 자명한 작은 변경에도 무거운 CI가 돌고, 이어진 변경 수십 개가 run 수십 번을
만든다 — 안정성에 기여하지만 필요 이상으로 비싸다. owner의 조건: tx라는 단위(무결성 경계)는 건드리지 않고
CI가 도는 규칙을 바꾼다. owner 결정(2026-12-02): 이어진 변경은 stacked pull request로 모아 한 번에 병합하고,
가벼운 변경의 생략은 path 규칙이 아니라 agent의 판단에 맡긴다(주석도 docs 표면이라 결정론적 술어가 없다).

## What Changes

- **닫힘의 끝이 둘이 된다** — land(지금까지의 close)와 park: 닫힌 transaction의 PR을 draft로 두고 다음
  transaction을 그 위에서 연다. park된 transaction들은 GitHub stack이 되어 한 번에 land한다 — transaction마다
  PR 하나·squash commit 하나는 그대로다.
- **`tx-hook park`·`tx-hook land`** — push, draft PR, stack 연결, label, ready, check 판정, 병합, 흔적 정리를
  code가 한다. 둘 다 다시 실행할 수 있다.
- **모든 PR은 draft로 태어난다** — `opened` event에는 stack도 label도 없어 gate가 판정할 수 없다.
- **light** — `--light`로 닫은 transaction은 `tx-light` label을 단다. stack에서는 top이 전체를 대변한다.
- **CI gate** — adopter의 workflow가 붙이는 식(`references/ci-gate.md`): draft가 아니고, light가 아니고, 혼자이거나
  stack의 top일 때만 job이 돈다. 이 repo의 test workflow가 첫 adopter다. seed는 결코 돌지 않는 배선만 보고한다.
- **guard** — parked branch는 base처럼 닫혀 있다. 동기화 remedy는 stack 전체를 옮긴다(`--update-refs`).

## Capabilities

### New Capabilities

- `tx-stack`: 닫힌 transaction의 park와 stack의 일괄 landing, light 선언, gate의 오배선 보고.

### Modified Capabilities

(없음)

## Impact

- `plugins/tx/`: `src/stack.py`(신규), `src/repo.py`·`src/open_tx.py`·`src/protect.py`·`src/commit_guard.py`·
  `src/state.py`·`src/seed.py`·`src/__main__.py`, skills `close`·`open`, `references/ci-gate.md`, README, tests.
  Version 0.18.2 → 0.19.0.
- `.github/workflows/test.yml`(gate 적용, base의 push trigger 제거), root `ARCHITECTURE.md`(결정 기록),
  `docs/research/github-stacked-pr-2026.md`.
