# question-after-silence — design

## Context

See proposal.md — Why; 요구는 specs. 실측은 `docs/research/turn-under-way-2026.md`. 정지를 붙드는 hook과 timer를 남기는 hook은 같은 Stop
event에서 나란히 돌아, 한쪽이 쓰는 marker를 다른 쪽이 읽으면 경합한다.

## Goals / Non-Goals

**Goals:** 잇달아 온 일 한 묶음에 물음 하나. 물음은 사라지지 않고, 도는 turn에 떨어지지 않는다. 상태와 판별이 늘지 않는다.

**Non-Goals:** advisor loop와 쉼 없는 own-end loop의 정지 — 거기서 hold와 directive는 loop를 미는 힘이다. launch·재정박의
notice와 hold의 문구 — 물음이 언제 오는지는 agent가 달리 행동할 사실이 아니다.

## Decisions

1. **모든 정지를 미룬다, 연 자를 가르지 않고.** 엔진이 말해 주는 것은 통로(`composer`, `task-notification`)이지 대화가 아니다. 기각:
   사람의 말을 나르는 monitor를 알아보기 — 어느 monitor가 사람의 것인지는 그 repository의 사실이다. 기각: 사람이 연 turn에만 더 긴
   대기 — 가르는 기계가 되돌아온다.
2. **대기는 4분이다.** 짧은 쪽의 prompt cache(5분)가 식기 전에 끝나는, 분 단위로 가장 긴 값이다. 어느 repository에서 재도 같은
   까닭에서 나온 값이라 한 loop의 event 간격에 맞추지 않는다. 기각: 30분 — 일을 남기고 멈춘 loop가 그만큼 선다. 기각: anchor의
   key나 설정 — 고를 근거가 없는 사람에게 선택을 넘긴다.
3. **도는 turn은 request의 표시로 안다.** gauge가 이미 듣는 `turn.step`에서 main의 request마다 표시를 쓰고 정지가 거둔다. 다음 request는
   정지 hook이 끝나야 나가므로, 표시의 존재가 곧 "마지막 정지 뒤로 main이 움직였다"이고 시각을 견줄 일이 없다 — 0.76.1은 표시와
   nonce의 mtime을 견줬는데, 정지 직후에 열린 turn의 표시가 나란히 도는 arm의 nonce보다 이르면 그 turn을 놓칠 수 있다(코드로 읽은
   것이고 재현하지 않았다). 기각: `turn.start` — 다른 Stop hook이 정지를 막으면 turn은 새 시작 없이 이어지고, 물음이 그 한가운데에
   떨어졌다(verify가 재현했다; tx의 sync nudge가 그런 hook이다). 기각: 정지가 아니라 `turn.complete`가 거두기 — 그 event 하나만
   어긋나면 표시가 남아 물음을 잃는다(결정 4의 반대쪽). 기각: main의 tool batch — 첫 tool이 도는 turn을 놓친다. 기각: transcript의
   시각 — idle session에도 row가 는다.
4. **gauge가 없으면 묻는다.** 표시가 없다는 것은 도는 turn을 모른다는 뜻이다. 물러나면 일을 남기고 멈춘 loop를 아무도 붙들지 않는다.
5. **launch·재개 뒤 아무 일도 하지 않은 정지는 곧바로 붙든다.** `/ploop:on`은 고지 한 줄만 싣고, loop를 다시 움직이는 것은 그 정지의
   hold다. main의 tool batch가 active marker보다 뒤인지로 가른다 — launch와 재개만이 그 marker를 찍으므로 새 상태가 없다. 정지가
   물음을 던지는 경우에 arm이 timer를 남기지 않는 것도 같은 판정에서 나와, 나란히 도는 둘이 어긋나지 않는다.
6. **harness의 `idle_prompt`를 쓰지 않는다.** 60초로 정해져 있어 묶음을 쪼개고, 사람이 자판을 건드린 뒤로는 오지 않는다.

## Risks / Trade-offs

- [일을 덜 끝내고 멈춘 loop가 4분 늦게 붙들린다] → 일이 바깥에서 오는 loop의 선언이다. 스스로 일을 찾는 loop는 쉼을 선언하지 않는다.
- [4분보다 촘촘히 turn이 이어지면 물음이 오지 않는다] → 그 turn들이 loop를 깨워 두고 있다. 멎으면 온다.
- [답을 4분 넘게 읽는 사람은 그 아래에서 hold 하나를 본다] → 대화 하나에 한 번이다. 0.76은 30분이었다.

## Migration Plan

없다. 도는 loop도 plugin을 다시 실으면(`/reload-plugins`) 얻는다. 옛 표시(`_spoken`)는 읽는 자 없이 남는다.
