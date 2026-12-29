# inbox

## Why

event로 사는 loop는 바깥의 것을 여러 길로 듣고, 길마다 잃는 때가 있다. monitor는 session과 함께 죽는다. session cron은 놓친 시각을 다시 울리지
않고 30일에 끝난다. 다른 session의 message는 살아 있는 session에만 간다. 그래서 며칠을 사는 loop의 운영자는 채널마다, 시각마다, session마다
잃지 않는 장치를 따로 짓는다.

## What Changes

- anchor frontmatter의 `inbox:`가 directory를 이름 짓는다. 거기 놓인 file 하나가 도착 하나다.
- 쉬는 loop는 그것으로 깨고, 일하는 loop는 tool 사이나 정지에서 받는다. 수정 시각이 앞날인 file은 그때 도착한다.
- 받은 turn이 끝나야 file이 사라진다.
- inbox가 있는 loop는 다른 깨울 것이 없어도 쉰다.
- `inbox:`를 쓰지 않는 anchor의 loop는 아무것도 달라지지 않는다.

## Capabilities

### New Capabilities

- `ploop-inbox`: 놓인 file이 loop에 닿고, 잃지 않는다.

### Modified Capabilities

- `ploop-own-rest`: 깨울 것에 inbox가 든다.

## Impact

- `plugins/ploop/src`, `bin/ploop-hook`, `hooks/hooks.json`(timer의 상한), define-purpose skill, tests, `ARCHITECTURE.md`(결정 32).
- Version 0.80.0 → 0.81.0. 구버전 plugin은 `inbox:`를 모른 채 오늘의 loop를 돈다.
