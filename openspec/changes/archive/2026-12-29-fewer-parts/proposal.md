# fewer-parts

## Why

ploop의 설계 정본은 74,000자, 코드의 절반은 설명이다. 읽는 쪽이 지불하는 값이고, 그 대부분은 지난 version의 이력, 조사 기록의 되풀이, 코드가
이미 말하는 것이다. 기계에도 하는 일이 끝난 부분이 남아 있다: 엔진이 compaction 지점을 직접 말해 주는데 transcript에서 그것을 다시 배우고,
더는 없는 옛 loop를 옮겨 준다.

## What Changes

- compaction 지점을 transcript에서 배우던 관측을 걷는다. 엔진의 수치와 compaction의 예고가 정비 지시를 부른다.
- 기억 directory가 없던 loop와 launch directory를 적지 않던 loop의 이주를 걷는다.
- 설계 정본은 이유와 기각만 남기고, 코드의 설명은 코드가 말하지 못하는 것만 남긴다.
- 그 밖의 동작은 같다.

## Capabilities

### New Capabilities

### Modified Capabilities

- `ploop-compaction-prep`: 관측된 지점이 사라진다.
- `ploop-memory`: 옛 loop의 이주가 사라진다.
- `ploop-docent`: launch directory의 판정이 기록 하나로 준다.

## Impact

- `plugins/ploop/src`, tests, `ARCHITECTURE.md`, `docs/research/`의 무참조 기록.
- Version 0.79.0 → 0.80.0.
