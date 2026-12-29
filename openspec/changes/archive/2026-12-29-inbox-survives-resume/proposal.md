# inbox-survives-resume

## Why

도착을 받은 turn에서 process가 죽고 session이 `--resume`으로 돌아오면 그 도착은 사라진다. 되돌리는 것은 launch와 `/ploop:on`뿐인데, 무인
machine은 죽은 뒤 그저 돌아올 뿐 아무도 그것을 치지 않는다. 다음 turn의 정지가 받은 적 없는 file을 지운다. 돌아온 session은 첫 turn이
끝날 때까지 inbox를 듣지도 않는다.

## What Changes

- 돌아온 session은 죽은 turn이 쥐고 있던 도착을 되돌린다 — 첫 prompt보다 먼저.
- anchor가 inbox를 이름 지었으면 turn을 기다리지 않고 다시 듣는다.

inbox가 없는 loop는 전과 같다.

## Capabilities

### New Capabilities

### Modified Capabilities

- `ploop-inbox`: 되돌리는 때에 session의 돌아옴이 든다.
