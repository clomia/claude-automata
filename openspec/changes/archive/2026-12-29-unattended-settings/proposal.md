# unattended-settings

## Why

무인으로 며칠을 도는 session에는 harness의 기본값 둘이 맞지 않는다. 한 시간을 쉬면 20만 token에서 context가 compact된다 — kit이 연 100만
window의 5분의 1이다. 그리고 주간 한도에 닿은 turn은 메뉴로 끝나고, 그 뒤에서는 어떤 wake도 배달되지 않아 사람이 닫을 때까지 loop가 선다(#195).

## What Changes

- init이 `idleCompaction: false`와 `env.CLAUDE_CODE_RETRY_WATCHDOG=1`을 쓴다.
- 이미 수렴한 repository는 session 시작에 뒤처졌음을 듣고, 다음 init이 그것을 더한다.

## Capabilities

### New Capabilities

### Modified Capabilities

- `init-cli`: 쓰는 전제조건 둘이 는다.

## Impact

- `claude_automata/settings.py`, tests, `INSTALL.md`, 이 repository의 settings. claude-automata 0.16.1 → 0.17.0.
