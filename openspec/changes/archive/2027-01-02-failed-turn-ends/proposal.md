# failed-turn-ends

## Why

turn이 돈다는 표시(`turn`)는 main의 첫 request에 서고 정지가 거둔다. API 오류로 끝난 turn에는 정지가 없어 표시가 남았고, inbox를 지키는 timer는 도는
turn의 것이라 여겨 그 뒤에 온 것을 모두 지나쳤다. 한도는 turn을 한가운데서 끊는다. 계속해도 된다는 말이 inbox에 와 있어도 다른 것이 깨우지 않으면
session은 세 시간 뒤의 heartbeat까지 서 있었다.

## What Changes

- main의 turn이 정지 없이 실패로 끝나면 그 표시도 끝난다. 그 뒤에 온 file은 여느 정지 뒤처럼 다음 turn을 연다.
- subagent의 실패는 main의 표시를 건드리지 않는다.

## Capabilities

### New Capabilities

### Modified Capabilities

- `ploop-inbox`: API가 실패한 turn 뒤의 도착.

## Impact

`plugins/ploop/hooks/gauge.ts`. 병합 전의 live session이 API 오류 뒤의 깨움까지 본다.
