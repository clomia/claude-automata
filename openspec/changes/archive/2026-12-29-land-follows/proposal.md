# land-follows

## Why

session이 도는 checkout은 base를 쥐고 있고, 작업은 다른 worktree에서 land한다. 그 checkout은 뒤에 남아, 거기서 도는 session은 land된 것을
읽지 못한다. 그리고 check가 긴 repository에서 `land`는 7분마다 손을 놓아, 부르는 쪽이 다시 불러 줘야 한다.

## What Changes

- `git config tx.baseFollows true`인 repository에서는 landing이 base를 쥔 worktree를 함께 앞으로 옮긴다.
- `land --wait <분>`이 check를 그만큼 기다린다.
- 청하지 않으면 둘 다 지금과 같다.

## Capabilities

### New Capabilities

### Modified Capabilities

- `tx-stack`: base를 쥔 worktree의 동행, 기다림의 길이.

## Impact

- `plugins/tx/src/stack.py`, tests, `README.md`. Version 0.24.2 → 0.25.0.
