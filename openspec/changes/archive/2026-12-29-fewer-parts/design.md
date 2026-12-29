# fewer-parts — design

## Context

See proposal.md — Why.

## Goals / Non-Goals

**Goals:** 읽을 것이 준다. loop의 한 생애 — launch, 감사, 쉼, compaction, 비상 종료, 완수 — 에서 hook의 출력과 기록이 0.79.0과 같다.

**Non-Goals:** agent가 듣는 말을 고치기.

## Decisions

1. **관측을 걷는다.** 엔진의 수치가 없는 자리 — module이 꺼졌거나, main과 다른 model의 subagent — 에서는 지시가 compaction의 예고 뒤로
   늦어지고, 그것도 놓치면 요약 지시가 받는다. 드문 자리의 여유를 위해 transcript의 형식을 읽는 유일한 코드를 둘 값이 없다.
2. **옛 loop의 이주를 걷는다.** 기억 이전의 loop가 launch된 지 4주, 기록 이전의 것은 다섯 달이 지났다.
3. **정본은 왜와 기각만 소유한다.** 무엇을 하는지는 spec, 측정은 조사 기록, 이력은 git이 이미 갖는다. 결정 번호는 코드와 기록이 가리키므로
   다시 쓰지 않는다.

## Risks / Trade-offs

- [걷어낸 까닭 가운데 다시 필요한 것이 있을 수 있다] → git history와 archive에 있다.
