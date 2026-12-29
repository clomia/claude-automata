# inbox — design

## Context

See proposal.md — Why; 요구는 specs. 쉬는 session을 깨우는 길로 ploop은 이미 `asyncRewake` hook을 쓴다: 정지마다 sh 하나가 timer를 지킨다.

## Goals / Non-Goals

**Goals:** 놓인 것은 반드시 한 번 닿는다. 놓는 쪽이 배울 것이 없다. 새 process도 새 예약기도 없다.

**Non-Goals:** 채널에 붙는 program, 되풀이되는 예약, 답을 보내는 길.

## Decisions

1. **형식은 file system의 것이다.** 이름은 아무것이나, 본문은 글, 시각은 수정 시각. 기각: header가 있는 형식 — 놓는 쪽마다 배워야 한다.
2. **이미 도는 sh가 본다.** inbox가 있으면 1분이 아니라 5초마다 깨어 file을 `test -nt`로 견준다. 그 밖의 loop는 그대로 1분이다.
   기각: plugin monitor — plugin을 켠 모든 session에 뜬다. 기각: `FileChanged` hook — 깨우지 못하고, 앞날의 시각을 모른다.
3. **도는 turn에는 그 turn이 집는다.** tool batch와 정지가 이미 지나는 자리다. sh는 turn이 도는 동안 울리지 않는다.
4. **두 단계로 사라진다.** 집을 때 이름을 바꾸고 그 turn의 정지가 지운다. launch와 `/ploop:on`이 남은 것을 되돌린다. 끝내 두 번 닿을 수는 있어도
   사라지지는 않는다.
5. **감시는 session과 함께 끝난다.** 죽은 session의 sh가 집으면 아무에게도 닿지 않는다. 매번 부모가 살아 있는지 본다.
6. **timer의 hook 상한을 여드레로 올린다.** 쉬는 loop는 이레마다 한 번 다시 물음을 받으며 감시를 잇는다. 상한은 32bit millisecond 안이다. 다른
   loop의 timer는 제 길이에서 끝난다.
7. **본문은 표시 사이에 놓는다.** 남이 쓰는 글이다. 표시는 매번 새로 지어 안에서 닫을 수 없다.

## Risks / Trade-offs

- [글을 쓰는 도중에 집힌다] → 점으로 시작하는 이름으로 쓰고 옮긴다. 정본과 define-purpose가 아닌 spec이 말한다.
- [같은 directory를 두 loop가 이름 짓는다] → 먼저 집은 쪽이 받는다.
