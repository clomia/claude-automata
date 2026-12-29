# linked-worktree

## Why

git은 한 branch를 한 worktree에만 내준다. 그래서 한 checkout이 base를 쥐고 있으면 같은 repository의 다른 worktree는 base에
설 수 없는데, tx는 거기서 열리지도(`open-tx`는 base branch 위만 받는다) 끝까지 닫히지도(land의 정리가 base로
switch한다) 않는다. 거절이 처방하는 `git switch <base>`도 git이 막는다. 동시성의 단위가 worktree라는 정본(root
ARCHITECTURE의 multi-instance)과 어긋나고, Claude Code가 session을 가르는 문서화된 길 — `claude --worktree`가 만드는
`worktree-<name>` branch — 에서도 같다.

## What Changes

- `open-tx`는 base가 갖지 않은 것을 하나도 쥐지 않은 checkout에서도 연다: base에 detach된 worktree, 제 commit이 없는 새
  branch. 제 commit이 있는 branch와 아직 열린 transaction에서는 종전처럼 거절하고, 처방이 linked worktree에서도 듣는다.
- land는 다른 worktree가 base를 쥐고 있으면 병합된 `origin/<base>`에 detach된 채 끝나고 그렇게 말한다. 그 worktree는
  건드리지 않는다.
- 같은 순간의 fetch 여럿이 공유 tracking ref를 다투어 진 쪽은 다시 fetch한다. 종전에는 "remote를 확인하라"며 거절됐다.
- base가 다른 worktree에 없으면 아무것도 달라지지 않는다.

## Capabilities

### New Capabilities

### Modified Capabilities

- `tx-stack`: transaction이 열리는 자리, landing이 끝나는 자리.

## Impact

- `plugins/tx/src/open_tx.py`, `plugins/tx/src/stack.py`, tests, `plugins/tx/README.md`.
- Version 0.23.0 → 0.24.0. skill 본문은 그대로다 — 자리를 말하지 않고 도달할 상태를 말한다.
