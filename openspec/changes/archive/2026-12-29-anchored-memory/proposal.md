# anchored-memory

## Why

loop의 기억은 session에 묶인 directory다. 끝이 없는 loop는 session을 갈아타는데 — anchor를 고쳐 새로 열거나, machine이 다시 켜지거나 —
그 기억은 새 session에 닿지 않는다. 그래서 그런 loop의 anchor는 제 기억이 다른 곳에 있다고 산문으로 말하고, ploop은 매 정지와
compaction마다 제 주소를 되말한다. main은 두 주소를 화해시켜야 하고, compaction 뒤에 그 글을 다시 읽을지는 잊은 쪽의 판단에 달려 있다.

같은 자리에 손실이 하나 더 있다: 같은 session의 relaunch가 승격 대기열을 지운다. anchor를 고치려고 off 뒤 다시 launch하는 운영자는
승격하지 않은 사실을 소리 없이 잃는다.

## What Changes

- anchor frontmatter의 `memory:`가 loop의 기억이 놓일 file이나 directory를 이름 짓는다. 그러면 모든 배달이 그 주소를 싣는다.
- 이름 지은 것이 file이면 launch와 compaction 뒤에 그 본문이 main 앞에 놓인다.
- 이름 지은 곳은 main의 것이다. subagent는 종전대로 ploop의 directory를 듣는다.
- launch는 승격 대기열을 지우지 않는다.
- `memory:`를 쓰지 않는 anchor의 loop는 relaunch의 대기열 말고는 아무것도 달라지지 않는다.

## Capabilities

### New Capabilities

### Modified Capabilities

- `ploop-memory`: 기억의 자리를 anchor가 정할 수 있고, 그 본문이 놓이고, relaunch가 대기열을 지킨다.
- `ploop-docent`: 기록 표면이 이름 지은 기억을 가리킨다.

## Impact

- `plugins/ploop/src`(`prompt.py`·`state.py`·`main.py`·`docent.py`·`__main__.py`), `hooks/hooks.json`(entry 하나), define-purpose·docent skill,
  tests, `ARCHITECTURE.md`(결정 27), root `MEMORY.md`.
- Version 0.78.0 → 0.79.0. 구버전 plugin은 `memory:`를 모른 채 오늘의 loop를 돈다.
