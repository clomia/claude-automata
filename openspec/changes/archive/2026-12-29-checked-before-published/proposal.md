# checked-before-published

## Why

심는 workflow의 두 검사는 pull request가 움직일 때마다 GitHub의 machine에서 돈다. 몇 초짜리지만 비공개 repository에서는 job마다 1분으로 세고,
달마다 주는 분이 다하면 필수 검사가 시작되지 못해 아무것도 land하지 못한다. 잡는 것은 있다: validate되지 않는 spec. 그러나 그것은 닫는 자리에서 이미
알 수 있는 일이고, 거기서 잡으면 push와 기다림도 없다.

## What Changes

- `land`와 `park`가 publish하기 전에 같은 두 검사를 한다. 실패하면 아무것도 push되지 않는다. workflow가 없는 repository는 전과 같다.
- 비공개 repository에서 GitHub는 tx가 검사한 pull request의 두 job을 건너뛴다. 건너뛴 job은 성공으로 보고되므로 필수 검사는 그대로다.
- 공개 repository와, tx를 지나지 않은 pull request에서는 전과 같이 돈다.

## Capabilities

### New Capabilities

### Modified Capabilities

- `tx-stack`: publish의 전제에 검사가 든다.
- `tx-seed`: workflow가 두 번째 검사를 건너뛰는 때.
