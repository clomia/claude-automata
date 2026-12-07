# heartbeat-prompt-standdown

## Why

armed loop는 turn이 끝날 때마다 3h timer(`asyncRewake` hook의 wrapper sh와 그 `sleep 10800`)를 하나 남긴다. 새 nonce가
이전 timer를 대체하지만, 대체된 timer도 3h를 다 잔 뒤에야 fire에서 nonce를 보고 자멸한다. 그래서 살아 있는 timer 수는
최근 3시간의 turn 끝 수와 같다. background 완료가 session을 자주 깨우는 loop에서는 이 수가 크게 불어난다. 실측 loop의
3시간 창 최대가 33개였고, 다른 loop는 `sleep 10800` 113개를 보고했다. timer 하나는 process 두 개다(실측 RSS 약 2MB씩).

무게보다 큰 비용은 주의력이다. heartbeat의 notice는 깨어난 agent에게 "background에 살아 있는 모든 것을 audit하고, 끝날
수 없는 것은 kill하라"고 지시한다. 그런데 그 목록을 bookkeeping만 하는 `sleep` 무리가 채운다. 보고한 agent는 이것을 분석한
뒤 사람에게 올렸다. 원 설계(archive `2026-07-30-ploop-heartbeat`)는 이 증가를 "stop마다 sh 하나, 최악 수십 MB-hour"로
수용했지만, agent의 audit에 미치는 비용은 그 셈에 없었다.

## What Changes

- wrapper(`bin/ploop-hook`)는 3h를 한 번에 자지 않고 1분씩 잔다. 한 분이 끝날 때마다 nonce 파일을 읽는다. 파일이 다른
  nonce를 담고 있으면(더 새 turn 끝이 감시를 소유한다) 그 자리에서 출력 없이 exit 0 한다. 살아 있는 timer는 armed
  session마다 하나와, 마지막 1분 안에 대체된 것들뿐이다.
- wake 판정은 바뀌지 않는다. 한 번 대체된 nonce는 다시 쓰이지 않으므로, 이 조기 자멸은 fire에서 어차피 일어날 자멸을
  앞당길 뿐이다. 읽지 못한 nonce는 증거로 치지 않는다. 그때 감시는 이어지고 fire가 판정한다.
- 정본(결정 19, 상태·hook 표)과 wrapper 주석이 이 형태와 이유를 적는다.

## Capabilities

### New Capabilities

(없음)

### Modified Capabilities

- `ploop-wake-integrity`: 대체된 timer는 1분 안에 물러난다 — arm scenario의 "interval을 자고 fire로 간다"에 그 예외가 붙는다.

## Impact

- `plugins/ploop/bin/ploop-hook`, `plugins/ploop/ARCHITECTURE.md`, `plugins/ploop/tests/test_main.py`.
  python의 arm·fire와 handoff 형식은 그대로다. ploop 0.72.0 → 0.73.0.
- 이미 떠 있는 session은 시작할 때 읽은 0.72.0 hook을 계속 쓴다. 새 형태는 update 이후 연 session부터 적용된다.
