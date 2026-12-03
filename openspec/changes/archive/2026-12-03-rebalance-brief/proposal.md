# rebalance-brief

## Why

rebalance의 brief는 검토의 네 대상과 기록의 경로만 주었다. owner 검토(2026-12-03): rebalance는 메타적인 추론이다
— 한참 물러서서 전체를 보는 일(가는 방향, 지나온 길, 놓친 것, launch 이후 달라진 것)이고, brief는 범용적이면서
그 깊이와 최적화를 끌어내야 하며, anchor 개정의 파급을 수행자가 따지게 해야 한다. 종전 brief는 물러설 자리를
말하지 않았고, 개정이 무엇을 건드리는지도 적지 않았다.

## What Changes

- **brief의 자리**: 진행 중인 round와 전략의 바깥에서 loop 전체를 본다 — launch가 당연시한 것, 실제로 걸은 길과
  지나친 것, 지금 선 곳, launch 이후 달라진 것.
- **물음 하나**: 지금 아는 것을 다 아는 사용자가 이 loop를 오늘 launch한다면. 방법은 여전히 주지 않는다. 경로를
  고른 agent의 자기 검토는 확인으로 기울므로 더 나은 경로를 찾으라고 말한다.
- **개정의 기준과 파급**: 그 사용자가 다르게 청했을 자리만, 사용자가 좇는 것 쪽으로. 개정은 옛 text 위에 섰던
  전부를 다시 판정하고 새 text는 옛 text를 통째로 대체한다 — 개정 전에 따지고 개정 뒤에 관철한다.

## Capabilities

### New Capabilities

(없음)

### Modified Capabilities

- `ploop-rebalance`: brief가 청하는 검토와 개정에 관해 적는 내용.

## Impact

- `plugins/ploop/src/prompt.py`(`format_rebalance_brief`), ARCHITECTURE.md(결정 29). Version 0.64.0 → 0.65.0.
