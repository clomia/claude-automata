# unattended-settings — design

## Context

See proposal.md — Why. 2026-12-03에는 idle compaction을 운영자의 것으로 두었다: 끄면 cache가 식은 뒤 context 전체를 다시 읽는다. owner가 뒤집었다 —
이른 compaction이 잃는 것이 그 비용보다 크다.

## Goals / Non-Goals

**Goals:** 쉬는 loop의 context는 스스로 고른 자리에서만 준다. 한도 뒤의 loop는 사람 없이 이어진다.

**Non-Goals:** 계정이 바뀐 것을 알아채 기다리는 turn을 끊는 기계. 바꾸는 쪽이 밖에 있고, 그쪽이 turn도 끊을 수 있다. 같은 일을 하는 둘째 손을
early access 위에 두지 않는다.

## Decisions

1. **repository의 settings에 쓴다.** 둘 다 거기서 듣는다(공식 settings·env-vars 문서).
2. **ploop의 launch는 요구하지 않는다.** 없어도 loop는 선다.

## Risks / Trade-offs

- [사람이 앉은 session도 한도에서 기다린다] → Esc가 끝낸다.
