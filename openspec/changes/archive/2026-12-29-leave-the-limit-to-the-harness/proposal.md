# leave-the-limit-to-the-harness

## Why

0.17.0부터 init은 `CLAUDE_CODE_RETRY_WATCHDOG=1`을 썼다. 그러나 harness는 usage limit에 닿은 session을 스스로 열어 둔 채 기다렸다가 잇는다
(`autoContinueAtUsageLimit`, 기본값). watchdog은 그 기다림을 turn 안으로 옮긴다: turn이 끝나지 않아 거절당했음이 밖에서 보이지 않고, 계정을
바꾸는 운영자는 바꿀 때를 잃는다. 일시 오류의 재시도도 10번에서 300번이 된다. 청하지 않은 설치까지 겪는 변화다.

watchdog만 푸는 것은 24시간 넘게 남은 주간 한도다. 그것을 만나는 machine의 운영자가 켠다.

## What Changes

- init은 그 key를 쓰지 않는다. 이미 적힌 것은 host의 것으로 남는다.

## Capabilities

### New Capabilities

### Modified Capabilities

- `init-cli`: 쓰는 전제조건에서 하나가 빠진다.
