# compact-at-rest — design

## Context

See proposal.md — Why; 요구는 specs. command hook에는 compaction을 시작할 길이 없다. hooks module은 `$.session.compact()`를 turn 사이에
부를 수 있고, `$.session.usage()`에서 엔진의 compaction 지점을 읽는다(early access). 실측은 `docs/research/compaction-at-rest-2026.md`.

## Goals / Non-Goals

**Goals:** 하지 않는 쪽으로 기운다 — 의심도, 뒤늦은 사실도, 멎은 부품도 compaction 없음으로 끝난다. 새 request를 만들지 않는다.

**Non-Goals:** advisor loop와 쉼 없는 own-end loop — 끝날 때까지 열린 일이 있다. compaction 뒤에 무엇이 남는가 — 요약 지시와
재정박의 것이고 바뀌지 않는다.

## Decisions

1. **main에게 묻는다.** 조용함은 증거가 아니다: 반쯤 된 변경도, 잠깐 자리를 비운 대화도 조용하다. 무엇이 이 context에만 있는지는
   main만 안다. 기각: 사용량과 조용한 시간으로 밖에서 판정하기.
2. **이미 가는 물음에 얹는다.** 침묵 뒤의 hold는 background가 비고 4분이 조용한 자리에 온다 — 따로 묻는 request가 필요 없다.
   70%가 되기 전에는 그 줄이 없다: 자리가 남은 context에서는 얻을 것이 없다.
3. **답은 행위다.** tool 없는 답은 이미 쉼을 뜻한다(결정 30). 산문의 낱말을 읽는 길은 결정 30이 기각했다.
4. **부름은 마지막 행위일 때만 선다.** 정비가 먼저이고 부름이 나중이라, 부름 뒤의 tool batch는 새 일이다. 부른 batch 자신도 끝날 때
   같은 hook을 지나므로 부름은 두 상태(`called`, `due`)를 갖고 첫 batch가 옮기고 둘째가 거둔다. background에 남은 일이나 깨울 것
   없는 정지, 다음 turn도 거둔다. 기각: 부름 뒤에 정비 지시를 주기 — 정비의 tool과 새 일의 tool을 기계가 가르지 못한다.
5. **문구는 다시 이어받을 수 있는가를 묻는다.** "열린 일이 있는가"가 아니다: 답을 기다리는 일은 언제나 있다. 그대로 두어야 할 넷은
   이름으로 적는다 — 이른 실수가 거기서 난다.
6. **실행은 module의 `turn.complete`에서, 기다리지 않고.** hook의 제 실행 시간에는 한도가 있고 compaction은 길다. 한 turn의 끝이 두 번
   알려질 수 있어 실행 중에는 다시 부르지 않는다: 확인과 표시 사이에 기다림이 없다.
7. **부름은 남은 물음의 답이다.** 정비한 tool은 일이지만, 부름이 "이어받을 기다림뿐"이라고 이미 답했다. 그래서 compaction 뒤에 같은
   물음이 다시 오지 않는다.

## Risks / Trade-offs

- [main이 반쯤 된 일을 다시 이어받을 수 있다고 잘못 답한다] → 넷을 이름으로 적고, 정비가 앞서고, 정비 지시와 요약 지시와 재정박이
  그대로 돈다. 기계는 가리지 못한다.
- [early access] → 수치가 없으면 권하지 않고, 실행이 거절되면 loop는 쉬던 대로 쉬며 부름은 다음 turn에 사라진다.
- [compaction 도중의 event] → 엔진이 쥐고 있다가 끝난 뒤 제 turn을 연다.

## Migration Plan

없다. 도는 loop도 plugin을 다시 실으면 얻는다.
