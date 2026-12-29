# own-rest

## Why

제 끝을 선언한 anchor(`end: own`)의 loop에는 끝이 없지만, 할 일이 없는 때는 있다: 남은 것이 누군가의 답이나 어떤
시각을 기다리는 것뿐인 loop다. 그런 loop에는 기다림을 대신하는 것 — 줄마다 turn을 여는 monitor, 예약된
wakeup — 이 떠 있는데, ploop은 그것을 보지 않는다. 매 정지를 hold로 되돌리므로 할 일 없는 깨움 하나가 harness의
연속 continuation cap(8)까지 request를 쓰고, agent가 까닭을 찾느라 tool을 부르면 그 셈마저 처음으로 돌아간다. 그
뒤의 잠은 heartbeat가 3시간마다 깨운다. 그 request 하나하나가 며칠을 쌓은 context 전체를 다시 읽는다.

기존 수단은 이 자리를 채우지 못한다. `/ploop:off`는 일 뒤의 물음과 compaction 뒤의 재정박까지 끈다. background shell로
기다리면 gate가 정지를 놓아 주지만 heartbeat는 깨우고, event마다 shell을 다시 띄워야 하며 그 사이에는 아무도 듣지
않는다.

## What Changes

- anchor frontmatter의 `rest: own`이 `end: own` 곁에서 쉼을 선언한다: 언제 쉴지는 loop의 것이다.
- 그 loop의 정지는 **일 뒤에 한 번** hold를 받는다. hold 뒤에 — 또는 그 뒤의 어떤 turn에서든 — main이 tool 없이
  답하면, 깨울 것(실행 중인 monitor나 예약된 wakeup)이 살아 있는 동안 그 정지는 그대로 지나가고 loop는 쉰다. loop는
  armed로 남는다.
- 깨울 것이 살아 있는 turn 끝은 heartbeat timer를 남기지 않고 앞선 timer를 물린다.
- 깨울 것이 없으면 쉬지 않는다: 오늘의 own-end loop처럼 매 정지를 붙들고 heartbeat를 남기며, hold가 그 까닭을 말한다.
- `rest:`의 다른 값, 그리고 `end: own` 없는 `rest:`는 launch를 차단한다. 개정(rebalance)은 `rest:`도 바꾸지 못한다.
- define-purpose가 이 선언을 선택지로 가르친다.
- key 없는 anchor의 loop는 아무것도 달라지지 않는다.

## Capabilities

### New Capabilities

- `ploop-own-rest`: anchor의 쉼 선언, 쉬는 조건, 쉬는 동안의 고요, 깨울 것이 없을 때의 거부.

### Modified Capabilities

- `ploop-own-end`: 매 정지를 hold로 되돌린다는 요구가 쉼을 선언하지 않은 loop의 것으로 한정된다.
- `ploop-wake-integrity`: 모든 armed 정지가 heartbeat를 남긴다는 요구에서 쉴 수 있는 정지가 빠진다.
- `ploop-rebalance`: 개정이 지키는 loop의 종류에 `rest:`가 든다.

## Impact

- `plugins/ploop/src`: `prompt.py`(frontmatter 판정·launch notice·hold), `main.py`(stop·heartbeat arm·tool batch·
  launch·on·amend), `state.py`(marker 하나).
- `plugins/ploop/skills/define-purpose/SKILL.md`, `plugins/ploop/ARCHITECTURE.md`, tests.
- `docs/research/session-wake-sources-2026.md`: 무엇이 idle session을 깨우고 정지 입력이 무엇을 싣는지의 실측.
- Version 0.74.1 → 0.75.0. 구버전 plugin은 `rest:`를 모른 채 오늘의 own-end loop를 돈다.
