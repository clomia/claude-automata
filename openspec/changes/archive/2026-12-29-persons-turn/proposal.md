# persons-turn

## Why

쉼을 선언한 loop(`rest: own`)는 일 뒤에 한 번 물음(hold)을 받는다. 사람이 그 session에 앉아 물으면 답은 대개 tool 하나를
쓰고 — 기록을 보거나 file을 읽는다 — 그 정지도 일 뒤의 정지라, 화면의 마지막에는 답이 아니라 hold 열 줄과 "남은 일이
없다"는 새 문장이 선다. 사람이 읽으러 온 것은 답이다. 대화의 물음마다 context 전체를 읽는 request도 하나씩 더 든다.

그렇다고 물음을 없앨 수는 없다: 사람이 일을 맡기고 떠난 turn이 도중에 멈추면, 다음 event가 올 때까지 아무도 묻지 않는다.

## What Changes

- 쉼을 선언한 loop에서 **사람의 말이 연 turn은 그 답으로 끝난다** — 깨울 것이 살아 있는 한 그 정지는 무엇을 했든 되돌려지지
  않는다.
- 그 turn이 남긴 물음은 미뤄진다: 사람이 열지 않은 다음 turn의 끝에, 또는 30분 동안 아무 turn도 끝나지 않으면 그때 묻는다.
- 누가 turn을 열었는지는 hooks module(`hooks/gauge.ts`)이 엔진에게서 듣는다. module이 돌지 않으면 오늘의 동작이다.
- loop 자신의 command(`/ploop:*`)는 사람의 말이 아니라 loop에 대한 행위라 종전대로 묻는다.
- 쉼을 선언하지 않은 loop는 아무것도 달라지지 않는다.

## Capabilities

### New Capabilities

### Modified Capabilities

- `ploop-own-rest`: 사람이 연 turn의 끝, 미뤄진 물음, 쉬는 session을 깨우지 않는다는 요구의 예외.

## Impact

- `plugins/ploop/hooks/gauge.ts`, `src/main.py`(stop·heartbeat arm·fire·on), `src/state.py`(marker 하나),
  tests, `ARCHITECTURE.md`, `docs/research/turn-origin-2026.md`.
- Version 0.75.0 → 0.76.0.
