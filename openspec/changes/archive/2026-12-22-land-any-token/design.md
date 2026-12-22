# Design — land-any-token

## Context

판정은 rollup row의 list 위에서 돈다: workflow마다 run id가 가장 큰 run만 남기고, conclusion으로 판정한다. 거부의
형태는 두 독립 보고(cli/cli#12597, #14627 — gh 2.86·2.102)에서 같다: exit 1, stderr 한 줄
`GraphQL: Resource not accessible by personal access token (….statusCheckRollup.contexts.nodes.0), …`. 거부는 check
run node마다 붙으므로, check가 아직 없는 head에서는 같은 query가 성공하고 빈 list를 준다.

fine-grained token이 받을 수 있는 권한(공식 권한표): `GET actions/runs`는 Actions read, `GET commits/{ref}/status`는
Commit statuses read, `PUT pulls/{n}/merge-async`는 Contents write. 병합과 정리는 원래 막혀 있지 않았다.

## Goals / Non-Goals

**Goals:** 어느 종류의 token으로도 land가 끝까지 간다. 거부는 거부라고 곧바로 말한다.

**Non-Goals:** check run을 읽을 수 있는 token의 판정을 바꾸는 것.

## Decisions

**D1 — rollup이 먼저고, 거부당했을 때만 좁은 읽기로 간다.** 기각한 대안:

- 모든 token에서 Actions run만 읽는다(issue의 (a)): App이 만든 check run이 판정에서 사라진다. required로 지정하지 않은
  App check — 이 repo의 secret scanner가 그렇다 — 가 실패해도 land가 병합하게 되고, ruleset은 required만 막는다. 읽을
  수 있는 token의 gate를 읽지 못하는 token에 맞춰 낮추는 셈이다.
- classic token을 요구한다(issue의 (b)): classic token은 계정의 모든 repo에 닿는다. 권한을 좁힌 session일수록 land를
  못 쓴다.

**D2 — 좁은 읽기도 rollup row로 답한다.** run과 status를 같은 모양의 row로 옮기므로 「가장 새 run」과 conclusion 판정은
한 벌이다. workflow는 이름 대신 `workflow_id`로 묶는다 — REST run의 `name`은 뜻이 분명하지 않다(gh source의 주석).

**D3 — run 하나가 제 job들을 대표한다.** job을 따로 묻지 않는다. run의 conclusion은 모든 job이 끝나야 쓰이고, 방금 생긴
run은 job이 아직 없어도 pending으로 보인다 — job list로 판정하면 그 run이 없는 것처럼 읽힌다. query도 run 수만큼 늘지
않는다. 승인을 기다리는 run만 예외다: job이 하나도 돌지 않았는데 REST는 completed·`action_required`로 답하므로(공개 repo의
PR 셋에서 확인) pending으로 읽는다. 대가는 둘이다: 실패를 job이 아니라 workflow 이름으로 말하고, `continue-on-error` job의 실패는 GitHub이 그 run을
성공으로 치는 대로 따른다.

**D4 — 거부만 거부로 읽는다.** GitHub이 권한 부족에 쓰는 문구 `Resource not accessible`이 표지다(GraphQL·REST 공통).
network 단절 같은 다른 실패는 오늘처럼 기다린다 — 한 번의 끊김이 classic token의 판정을 좁히거나 land를 끝내면 안 된다.
좁은 읽기 둘 중 하나만 실패해도 판정하지 않는다: 반쪽 답은 나머지 반을 green으로 읽게 한다. 문구가 바뀌면 퇴행은
오늘의 동작(기다리고 exit 3)이다.

**D5 — 읽지 못한 것은 land 뒤에 한 번 말한다.** App check가 required면 병합 자체를 GitHub이 막고 그 이유가 그대로 나온다.
required가 아니면 land가 끝난 뒤 agent가 볼 수 있도록 결과와 함께 적는다.

## Risks / Trade-offs

- [좁은 읽기에서 실패한 App check가 병합을 막지 않는다] → 결과에 적고, README가 required 지정을 길로 댄다.
- [이 machine에는 fine-grained token이 없어 실제 거부로 끝까지 돌려 보지 못했다] → 거부 문구는 독립 보고 둘과 issue로,
  두 endpoint의 응답은 실제 head로 확인한다(tasks 2.1). 어긋나면 D4의 퇴행이다.
