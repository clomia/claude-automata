# opening-run

## Why

draft로 연 PR을 곧바로 ready로 바꾸면 gate된 job이 두 번 돌 수 있다. GitHub는 `opened`의 run을 몇 초 뒤에
만드는데, 그때 PR이 이미 ready면 그 run도 gate를 통과한다 — 혼자 land하는 transaction과 stack의 top에서,
아홉 번에 한 번 관측됐다(`docs/research/github-stacked-pr-2026.md`). "gate된 check는 landing당 한 번"이 깨진다.

## What Changes

- `land`가 자신이 방금 연 PR은 `opened`의 run이 check로 보일 때까지(최대 30초) draft로 둔 뒤 ready로 바꾼다.

## Capabilities

### New Capabilities

(없음)

### Modified Capabilities

- `tx-stack`: "Every pull request is born a draft" — 같은 landing에서 연 PR의 ready 시점.

## Impact

- `plugins/tx/src/stack.py`, tests. Version 0.19.1 → 0.19.2.
- `docs/research/github-stacked-pr-2026.md`.
