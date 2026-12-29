# question-after-silence

## Why

쉼을 선언한 loop(`rest: own`)의 물음(hold)은 일한 turn의 정지마다 온다. 일이 monitor로 들어오면 event 하나가 turn 하나이므로,
잇달아 온 event마다 물음이 하나씩 붙고 답은 거의 "남은 일이 없다"다 — 그때마다 쌓인 context를 다시 읽는다. 0.76.0은 사람이 연
turn의 물음을 미뤘지만, 사람의 말도 monitor를 거쳐 오면 사람이 연 turn이 아니다: 화면 앞의 사람은 여전히 답마다 hold와 그 문장을
본다(#202).

## What Changes

- 깨울 것이 살아 있는 동안 쉼을 선언한 loop의 정지는 **누가 turn을 열었든** 지나간다. 일이 남긴 물음은 4분 동안 새 turn이
  열리지 않으면 한 번 온다.
- launch되거나 재개된 뒤 아무 일도 하지 않은 loop는 종전대로 곧바로 물음을 받는다.
- 누가 turn을 열었는지 가르던 것이 사라진다: 사람의 turn이라는 요구, 그 표시, gauge의 `prompt.submit`. gauge는 main이
  request를 보냈다는 것만 적는다.
- 깨울 것이 없는 loop, 쉼을 선언하지 않은 loop는 아무것도 달라지지 않는다.

## Capabilities

### New Capabilities

### Modified Capabilities

- `ploop-own-rest`: 물음이 오는 때가 정지에서 침묵으로 옮겨 가고, 사람의 turn이라는 구분이 사라진다.

## Impact

- `plugins/ploop/hooks/gauge.ts`, `src/main.py`(stop·heartbeat arm·fire·on), `src/state.py`(marker 하나가 다른 하나를 대신한다),
  tests, `ARCHITECTURE.md`, `docs/research/turn-under-way-2026.md`(`turn-origin-2026.md`를 대신한다).
- Version 0.76.1 → 0.77.0.
