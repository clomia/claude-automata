# word-with-the-change

## Why

session이 base 위에서 시작하면 transaction부터 열라는 말을 듣는다. 하루에도 수백 session이 다른 일을 하러 열리는 repository에서는 거의 모두에게
해서는 안 될 일을 청하는 말이다. 바꾸려는 session에게는 겹친 말이다: 첫 편집과 commit을 막는 guard가 바로 그때 같은 말을 한다.

## What Changes

- base 위, land가 남긴 자리, parked transaction 위의 session은 시작에 그 말을 듣지 않는다. guard는 그대로다.
- parked인 채 land하지 않은 것은 guard가 말하지 않으므로, base에서 transaction을 여는 때에 말한다.

## Capabilities

### New Capabilities

### Modified Capabilities

- `tx-stack`: transaction을 열라는 말이 오는 때.
