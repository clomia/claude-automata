# Design — prepare-clears-the-environment

## Context

정비 지시는 한 문구(`format_prepare_notice`)이고 두 경로로 나간다: 사람의 `/ploop:prepare-compact`(UserPromptExpansion)와
자동 compaction 앞의 PostToolBatch — armed loop의 main과 subagent(advisor·narrator 제외)에게, 두 compaction 사이에 한
번. 지시와 compaction 사이의 폭은 6만 token이다. background의 audit을 말하는 문구는 heartbeat notice 하나뿐인데, 3h 동안
정지가 없을 때만 나가므로 활발히 도는 loop는 듣지 못하고, 파일시스템의 흔적은 다루지 않는다.

## Goals / Non-Goals

**Goals:** compaction 경계를 넘는 작업 환경에는 그 agent가 아직 쓰는 것만 남고, memory는 그 남은 것을 적는다.

**Non-Goals:** 기계가 환경을 대신 치우거나 치워졌는지 검증하지 않는다 — 무엇이 죽었는지는 agent의 판단이다. heartbeat
notice와 요약 지시는 바꾸지 않는다. 지시의 시점·폭도 그대로다.

## Decisions

**D1 — 새 지시가 아니라 같은 지시의 앞 절반이다.** 문구는 한 사실에서 두 일을 끌어낸다: 첫 줄 "여기에만 사는 것은
사라진다"는 그대로이고, 그 아래 `First …`·`Then …`이 나란히 선다. 무엇이 아직 필요한지도 여기에만 사는 것이므로
환경 정리의 까닭을 따로 적지 않는다 — 적으면 첫 줄의 재언이고, agent는 두 일을 한 정비로 읽지 못한다. 사실로 여는 것은 hook이 넣는 context가 out-of-band
명령처럼 읽히면 injection으로 취급되기 때문이기도 하다(결정 28의 기존 제약). 기각한 대안:

- 별도 skill·별도 hook: 시점이 같고 까닭이 같은 일을 둘로 나누면 agent는 두 지시의 순서를 스스로 맞춰야 한다.
- launch rules에 "수시로 정리하라": 상시 규율은 compaction을 거치며 흐려지고, 정리할 때를 말해 주지 않는다. compaction
  앞은 기계가 아는 유일하게 주기적인 자리다.
- round 지침(정지마다): 정지는 compaction보다 훨씬 잦아, 매번의 정리 지시는 진행 중인 작업을 건드리게 한다.

**D2 — 환경이 먼저, memory가 나중이다.** 거꾸로면 memory가 곧 치워질 것을 적거나, 치운 뒤 한 번 더 고쳐야 한다. 대가는
폭이다: 정리가 6만 token을 다 쓰면 memory 최신화가 compaction에 잘린다. 그때는 요약 지시가 memory에 없는 것을 요약에
싣는다(기존 안전망). 실전의 자동 지시 뒤에 폭이 넉넉히 남았다는 owner의 관측이 이 순서를 받친다 — 측정이 아니라
관측이므로 정본의 한계에 적는다.

**D3 — 문구는 도달할 상태만 담는다.** 판정 기준은 "더는 필요 없는 것" 하나이고(낡은 것은 그 한 경우다), 치울 것의 종류도
방법도 적지 않는다 — 환경을 아는 것은 agent다. 열거는 목록 밖의 흔적을 가리고, 목록에 든 것을 치우라는 지시로
읽힌다: 가령 제가 띄운 subagent를 정리할지는 지시가 아니라 받는 agent의 재량이다(owner 결정 2026-12-15).

**D4 — 범위는 받는 agent 자신의 작업이 남긴 것이다.** 그 context가 판정할 수 있는 전부이고, 자동 지시는 subagent에게도
간다 — 그 곁에는 형제의 worktree·process가 있다. 문구는 받는 이를 가리지 않고 "your work"로만 말한다: main에게는
위임한 작업 전체가, subagent에게는 제 몫이 그것이다.

## Risks / Trade-offs

- 쓰이는 것을 지울 수 있다 — 판정은 그 context를 가진 agent의 것이고, 그 context가 사라진 뒤의 판정보다 낫다. 지시는
  "no longer needed"만 말하고 의심스러운 것을 지우라고 하지 않는다.
- 문구의 준수는 기계가 보지 않는다(memory 최신화와 같다).
