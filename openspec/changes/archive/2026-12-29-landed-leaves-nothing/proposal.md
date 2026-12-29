# landed-leaves-nothing

## Why

land한 것이 두 곳에 남는다.

- **원격 branch.** transaction은 `<prefix>/<scope>/<slug>`로 land하고 그 이름만 지운다. 이어서 일하려고 제 이름(`tx-<slug>`)으로도 push한
  branch는 병합된 뒤에도 원격에 선다. spec은 흔적이 남지 않는다고 말한다.
- **archive.** land한 change의 글이 `openspec/changes/archive/`에 쌓이기만 한다. 이 repository에서는 추적 file 651개 가운데 448개, 62만
  자다. 모든 검색이 지난 주장으로도 답한다. 그 글은 그것을 land한 commit이 이미 지니고 있다.

## What Changes

- `land`는 제 이름으로 push된 원격 branch도 지운다 — 거기 선 것을 이 transaction이 지녔던 적이 있을 때만.
- repository가 청하면(`TX_CLEAR_ARCHIVE`), 다음 change를 archive할 때 base에 이미 있는 change들이 tree를 떠난다. 청하지 않은 repository는
  전과 같다.

## Capabilities

### New Capabilities

### Modified Capabilities

- `tx-stack`: land가 남기지 않는 것이 둘 는다.
