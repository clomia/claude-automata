# land-any-token

## Why

fine-grained token으로는 `tx-hook land`가 병합에 닿지 못한다. `checks()`가 읽는 check rollup에는 check run이 실리는데,
GitHub은 fine-grained token에 check run 권한을 주지 않고(공식 문서의 fine-grained token 한계: "call the Checks API"),
거부된 row 하나가 `gh pr view` 전체를 실패시킨다. `checks()`는 실패한 query를 "아직 보고된 것이 없다"로 읽으므로 land는
check가 모두 green이어도 제 대기를 다 쓰고 exit 3으로 끝난다. 그 session은 land 밖에서 손으로 병합하고, `settle`이 치울
branch가 남는다(issue #190: PR 21개 중 하나의 branch가 6일 동안 남았다).

## What Changes

- check run을 거부당하면 land는 그 token이 받을 수 있는 것 — head의 workflow run과 commit status — 으로 판정한다. 읽을
  수 있는 token의 판정은 그대로다.
- 그렇게 land했으면 App이 만든 check는 읽지 못했다고 말한다.
- 그것마저 거부당하면 기다리지 않고 곧바로, 필요한 권한을 대며 거부한다.
- README가 fine-grained token에 필요한 권한을 적는다.

## Capabilities

### New Capabilities

(없음)

### Modified Capabilities

- `tx-stack`: 거부된 읽기를 check 없는 head와 구별하는 요구가 생기고, 「Landing waits for the stack's checks」의 판정 범위는
  token이 읽을 수 있는 check가 된다.

## Impact

- `plugins/tx/src/stack.py`, `plugins/tx/tests/test_stack.py`, `plugins/tx/README.md`, `MEMORY.md`(land의 판정 범위).
  tx 0.22.2 → 0.23.0.
- 다루지 않는다: PR의 head가 아닌 branch(이어서 push한 branch)의 정리. issue #190도 이 문제와 별개로 적었다.
