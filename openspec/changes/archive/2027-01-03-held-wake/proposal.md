# held-wake

## Why

구독의 한도가 서 있는 동안 Claude Code는 첫 깨움에만 turn을 열고, 그것이 거절되면 그 뒤의 것은 대화에 적기만 한다. turn이 열리지 않으면 그 끝도
없어 ploop은 다음 timer를 남기지 못했다: 한도 안에서 둘째로 온 file부터는 아무것도 깨우지 못하고, loop는 reset까지 inbox도 heartbeat도 잃었다.
한도는 reset보다 일찍 풀리기도 하고, 그것을 알리는 말이 바로 inbox로 온다.

## What Changes

- ploop이 보낸 깨움에 3초 안에 request가 따르지 않으면 gauge가 prompt를 한 번 내어 turn을 연다.
- 배포 전의 live session이 구독으로 login하고, 그 한도에 붙들린 깨움을 지난다.

## Capabilities

### New Capabilities

### Modified Capabilities

- `ploop-wake-integrity`: 보낸 깨움은 turn을 연다.

## Impact

`plugins/ploop`. 한도가 선 적 없는 session에서는 달라지는 것이 없다.
