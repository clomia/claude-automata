# loaded-install

## Why

version-up은 같은 plugin의 install이 여럿이면 가장 오래된 version을 session의 것으로 여겼다. Claude Code가 싣는 것은 목록의 첫째다. plugin이 user
scope에도 있으면, 채택한 repository의 하위 folder에서 연 session은 제 folder의 row를 목록 끝에 남긴다. 그 row는 실리지 않고 어떤 update도 옮기지
않으므로, 다음 release부터 그 folder의 session마다 최신이 도는데 뒤처졌다고 말한다. 거꾸로 다른 folder나 worktree에서 만든 옛 install이 실제로 돌 때는
말하지 않았다.

## What Changes

- 도는 version은 session에 닿는 install 가운데 목록의 첫째다.
- session에 닿는 것은 user·managed scope의 install과, 같은 repository의 어느 folder나 worktree에서든 만든 install이다.

## Capabilities

### New Capabilities

### Modified Capabilities

- `update-convergence`: 뒤처졌는지를 실제로 도는 install로 판단한다.

## Impact

`plugins/version-up`. 뒤처지지 않은 session은 전보다 조용하고, 뒤처진 worktree의 session은 처음으로 듣는다.
