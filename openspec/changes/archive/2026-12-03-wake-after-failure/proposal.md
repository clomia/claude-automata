# wake-after-failure

## Why

heartbeat는 Stop에만 걸려 있었다. API 오류로 끝난 turn — 장애, usage limit — 에는 Stop이 오지 않고
StopFailure가 온다: 새 timer가 남지 않는다. 마지막 Stop이 남긴 timer가 한 번 더 울리지만, 그 wake의 turn도
실패하면 아무것도 남지 않아 loop는 사람이 돌아올 때까지 잔다. reset이 24시간 넘게 남은 usage limit(주간
한도)에는 harness의 자동 재개도 시작되지 않는다 — 몇 주짜리 무인 loop가 정확히 이 자리에서 죽는다.
종전 정본은 "API error는 hook을 부르지 않는다"고 적었고, #179는 이 자리를 "실측하지 못했다"로 남겼다.

실측(2026-12-03, 2.1.335): 닿지 않는 endpoint로 연 session에서 StopFailure에 건 `asyncRewake` hook이 exit 2로
session을 깨웠고, 그 turn의 실패가 다시 hook을 불렀다(세 번 연속). wake의 상한은 번들에서 읽었다: 2초 안에
끝난 hook의 wake만 세고 60초 넘게 돈 hook의 wake는 언제나 turn을 연다 — heartbeat는 셈 밖이다.

## What Changes

- heartbeat entry를 StopFailure에도 등록한다. 실패한 wake가 다음 timer를 남기고, API가 답하는 첫 wake에서
  loop가 이어진다.
- 정본을 실측에 맞춘다: 결정 19, risk 1(#179가 적은 "heartbeat도 여덟 번에서 멎는다"는 틀렸다), 결정 15
  (`Interrupt`는 쓰지 않는다 — 확정), 결정 16(`MCP task` 실측), 결정 12(`omitClaudeMd` 실측), 결정 25.

## Capabilities

### New Capabilities

(없음)

### Modified Capabilities

- `ploop-wake-integrity`: API 오류로 끝난 turn도 heartbeat를 arm한다.

## Impact

- `plugins/ploop/hooks/hooks.json`, `src/main.py`·`state.py`·`docent.py`(docstring), `ARCHITECTURE.md`, tests.
  ploop 0.71.0 → 0.72.0.
