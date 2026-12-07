# Design — heartbeat-prompt-standdown

## Context

heartbeat의 두 phase는 python이고 그 사이의 3h는 wrapper sh가 잔다(uv는 exec돼도 상주하므로 — 결정 19). arm은
`session nonce seconds`를 handoff하고, sh는 `sleep "$3"` 한 번으로 잔 뒤 fire를 부른다. 대체는 fire 시점에야 관측된다.
proposal의 Why가 그 결과다.

harness 쪽 사실(2.1.337 번들에서 읽음):

- 출력 없이 exit 0으로 끝난 async hook은 아무것도 배달하지 않는다("produced no response payload — skipping attachment").
  조기 자멸은 대화에 흔적을 남기지 않는다. 오늘의 fire 시점 자멸도 같은 경로다.
- wake 상한은 exit 2인 wake만 세고, 60초 넘게 돈 hook의 wake는 언제나 turn을 연다. 조기 exit 0은 상한 밖이고, 3h를 다
  잔 timer의 wake도 그대로다.
- 대기 중인 async hook은 harness의 pending map에 하나씩 남는다(teardown이 남은 것을 kill한다). 대체된 timer가 일찍 끝나면
  이 map도 함께 줄어든다.

## Goals / Non-Goals

**Goals:** 대체된 timer가 대체된 뒤 1분 안에 사라진다. 어떤 timer가 wake하는지는 오늘과 같다.

**Non-Goals:** `/ploop:off`·수렴 뒤의 timer는 다루지 않는다. 그런 timer는 loop마다 많아야 하나이고, 지금처럼 fire에서
자멸한다(D4). 비활성 session의 정지마다 arm이 python을 한 번 띄우는 비용도 이 change의 범위 밖이다.

## Decisions

**D1 — sh가 1분씩 자며 nonce 파일을 읽는다.** 한 분마다 `sleep 60` 한 번과 `cat` 한 번이 든다. 살아 있는 timer는 armed
session마다 하나와 마지막 1분 안에 대체된 것들뿐이다. 기각한 대안:

- 새 arm이 이전 timer를 PID·PGID로 kill: 이미 끝난 timer의 PID가 재사용되면 무관한 process를 죽인다. 이 위험은 기록과
  정리로 줄일 수 있을 뿐 없앨 수 없다.
- python이 매분 판정: 분마다 interpreter가 기동한다. fire에는 "계속 기다려라"라는 세 번째 결과가 생긴다.
- session당 한 timer가 deadline을 연장: harness가 hook을 제 timeout(11100s)에 죽인다. 결국 timer 사이의 교대가 필요하고,
  그 교대에서 이전 timer가 물러나는 일이 바로 이 poll이다.
- 더 짧은 slice(예: 10초): 무리의 상한은 1분일 때와 크게 다르지 않은데 process churn만 여섯 배가 된다.

**D2 — 대체의 증거만이 감시를 끝낸다.** poll은 nonce 파일이 존재하면서 다른 값을 담을 때만 exit 0 한다. 파일이
없으면(launch가 round state를 지웠거나, sh의 경로가 state 배치와 어긋났거나) 감시를 이어가고 fire가 판정한다. sh의
경로가 drift하더라도 퇴행은 종전의 무리일 뿐 잃은 wake가 아니다. 이 조기 자멸이 fire 판정을 바꾸지 않는 이유: nonce는
arm마다 새 uuid4라서 한 번 대체된 값은 다시 쓰이지 않는다. 따라서 poll이 대체를 본 timer는 fire 시점에도 다른 nonce를
보거나 nonce를 보지 못하고, fire는 두 경우 모두 자멸한다. 쓰기 도중의 빈 읽기도 대체하는 쓰기에서만 생긴다.

**D3 — 경로는 sh가 `CLAUDE_PLUGIN_DATA`와 handoff의 session으로 짓는다.** post-tool-batch fast path가 active marker의
경로를 짓는 방식과 같다. handoff 형식은 그대로다. 대안으로 arm이 경로를 handoff하는 방법이 있지만, 공백을 견디는 해석을
하려면 줄 단위 handoff로 바꿔야 해서 더 무겁다. 이 derivation과 `Workspace`의 결속은 test가 맡는다: test는
`Workspace(...).heartbeat_nonce_path`로 nonce를 쓴다.

**D4 — poll은 active marker를 보지 않는다.** 보면 off·수렴 뒤의 timer 하나를 3h 일찍 거둘 수 있다. 대신 sh가 경로를
하나 더 짓게 되고, 그 경로가 drift하면 감시를 *끝내는* 방향으로 틀린다. 즉 wake를 잃는다. D2의 원칙과 어긋난다.

**D5 — handoff의 interval이 양의 정수가 아니면 timer는 자지도 울리지도 않고 물러난다.** 오늘은 `sleep`이 잘못된 interval에 실패해서 wake가 없다
(fail closed). loop의 조건문은 같은 입력에서 곧장 fire로 빠진다. 기존 handoff guard 한 줄에 검사를 더해 실패 방향을
보존한다.

## Risks / Trade-offs

- [poll의 stderr가 exit 0과 함께 남으면 harness가 응답으로 붙잡는다] → `cat`의 stderr를 버린다. poll의 출구는 무음
  exit 0과 fire의 status 둘뿐이다.
- [1분 slice 때문에 interval이 60의 배수가 아니면 최대 59초 늦게 울린다] → `HEARTBEAT_SECONDS`(10800)는 60의 배수다.
  3h에 대한 1분은 의미 있는 차이가 아니다.
- [`ps`에 보이는 timer] → 이제 armed session마다 `ploop-hook heartbeat`와 `sleep 60` 한 쌍이다. 3h짜리 `sleep` 무리는
  사라진다.

## Migration Plan

plugin 안에서 바꾸는 것뿐이다. 0.72.0 session이 남긴 timer는 지금처럼 3h 뒤 자멸한다. 되돌리려면 revert하면 된다.
