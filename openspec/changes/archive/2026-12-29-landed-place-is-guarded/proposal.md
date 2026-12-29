# landed-place-is-guarded

## Why

0.24.0부터 linked worktree의 land는 병합된 base에 detach된 채 끝난다. 그 자리는 base와 같은 자리인데 guard는 branch 이름으로만
판정해 침묵한다: 추적 file의 편집과 commit이 막히지 않고, 거기서 만든 commit은 base에 없으므로 다음 `open-tx`가 거절한다 —
transaction 밖의 일이 갇힌다. tx가 스스로 만든 자리라 tx가 지켜야 한다.

## What Changes

- land가 남긴 detached checkout에서 두 guard가 base에서처럼 막고, session 시작이 그 사실을 말한다.
- 그 밖의 detached checkout — bisect, tag의 조사, 손으로 detach한 worktree — 은 종전대로 자유롭다.

## Capabilities

### New Capabilities

### Modified Capabilities

- `tx-stack`: landing이 끝난 자리가 닫힌 자리임을 더한다.

## Impact

- `plugins/tx/src/repo.py`·`protect.py`·`commit_guard.py`·`state.py`, tests, README. Version 0.24.0 → 0.24.1.
