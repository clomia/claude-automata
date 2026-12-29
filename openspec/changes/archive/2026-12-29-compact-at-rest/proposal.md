# compact-at-rest

## Why

compaction은 window가 찰 때, 곧 일의 한가운데에 온다. 정비 지시가 앞서도 잘리는 것은 그때 쥐고 있던 원문이다. 쉼을 선언한 loop에는
잃을 것이 없는 자리가 따로 있다 — 남은 것이 기다림뿐이고 그 전부를 기억이나 파일에서 다시 이어받을 수 있을 때다. 그 자리에서
compact하는 길이 loop 안에는 없고, 밖에서 사용량과 조용한 시간만 보고 거는 것은 반쯤 된 변경 앞에서도 건다. 너무 이른 compaction이
너무 늦은 것보다 나쁘다.

## What Changes

- 쉼을 선언한 loop의 물음(hold)은 main의 context가 compaction 지점의 70%를 넘었으면 한 줄을 더 싣는다: 다시 이어받을 수 있는 기다림만
  남았으면 정비하고 마지막 행위로 compaction을 부르라, 아니면 그대로 두라.
- main이 부르면 그 turn이 끝날 때 compaction이 돈다. 뒤따른 tool, background에 남은 일, 다음 turn은 부름을 거둔다.
- 부르지 않으면 아무것도 달라지지 않는다. 쉼을 선언하지 않은 loop에는 그 줄이 없다.
- archive된 change 둘에서 한 소비자의 이름을 걷어낸다.

## Capabilities

### New Capabilities

- `ploop-compaction-at-rest`: 쉬는 자리에서 main이 부르는 compaction — 언제 권하고, 언제 서고, 무엇이 거두는가.

### Modified Capabilities

## Impact

- `plugins/ploop/hooks/gauge.ts`, `src/main.py`·`prompt.py`·`state.py`·`__main__.py`(entry 하나), tests, `ARCHITECTURE.md`(결정 31),
  `docs/research/compaction-at-rest-2026.md`.
- Version 0.77.0 → 0.78.0.
