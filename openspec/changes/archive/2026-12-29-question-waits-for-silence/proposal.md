# question-waits-for-silence

## Why

쉬는 loop에서 사람의 turn이 남긴 물음은 30분의 침묵 뒤에 오기로 했다(0.76.0). 그 timer가 잰 것은 침묵이 아니라 "끝난 turn이
없음"이었다: 사람의 turn 뒤에 열린 turn이 그 시각까지 일하고 있으면, 물음이 도는 일 한가운데에 떨어진다.

정본에도 실측과 어긋난 주장이 있다: API가 거절한 뒤의 loop를 heartbeat가 언제나 깨운다고 적었지만, 주간 한도의 메뉴가 떠 있는
동안 그 wake는 배달되지 않는다.

## What Changes

- 물음의 timer는 그 뒤로 turn이 하나라도 열렸으면 울리지 않고 물러난다. 그 turn의 끝이 다시 판정한다.
- 정본이 주간 한도를 수용한 한계로 적는다. 동작은 바뀌지 않는다.

## Capabilities

### New Capabilities

### Modified Capabilities

- `ploop-own-rest`: 미뤄진 물음이 기다리는 것이 침묵임을 못박는다.

## Impact

- `plugins/ploop/src/main.py`(heartbeat fire), tests, `ARCHITECTURE.md`. Version 0.76.0 → 0.76.1.
