# persons-turn — design

## Context

See proposal.md — Why; 요구는 specs. 정지 hook의 입력에는 누가 turn을 열었는지가 없고, `UserPromptSubmit`은 사람의 prompt와
background의 알림에 똑같이 오며 `source`를 싣지 않는다(2.1.354 실측 — 타입 정의는 그 field를 적되 "Payloads may omit it while
the field rolls out"이라 한다). hooks module의 `prompt.submit`은 `origin.kind`를 싣는다: 사람의 Enter는 `composer`(slash command와
도는 turn 위에 친 것도), monitor·subagent·`asyncRewake`의 깨움은 `task-notification`이다.

## Goals / Non-Goals

**Goals:** 대화하는 동안 화면의 마지막은 답이다. 물음은 하나도 사라지지 않는다. module이 없는 자리의 동작은 0.75.0 그대로다.

**Non-Goals:** 사람의 물음에서 비롯해 background로 넘어간 일 — 그 완료가 여는 turn은 사람이 연 것이 아니어서 종전대로 물음을
받는다. advisor loop와 쉼 없는 own-end loop — 거기서는 사람이 없다는 전제가 선다(결정 25).

## Decisions

1. **판정은 엔진의 사실로 한다.** 기각: prompt의 앞글자(`<task-notification>`)로 가르기 — 형식에 기대고, 다른 session의
   message와 예약된 prompt를 가르지 못한다. 기각: `UserPromptSubmit` command hook — 지금은 답이 없고, 모든 session의 모든
   prompt에 process를 하나 얹는다(결정 15). `source`가 실리면 그때 다시 본다.
2. **gauge가 함께 진다.** 엔진은 plugin 하나에 module 하나만 받는다 — `hooks.json`의 `modules`에 둘째를 적자 plugin 전체의
   load가 거부됐다(2.1.354 실측). file은 통째로 검사되므로 한 표면의 변화가 두 표시를 함께 끌 수 있고, 그때는 둘 다
   종전의 동작으로 돌아간다. 원칙은 그대로다: 표시를 남길 뿐, 판정은 command hook의 것이다.
3. **물음은 버리지 않고 미룬다.** 다음 event가 물으면 된다는 길은 기각했다: 사람이 일을 맡기고 떠난 turn이 "계속할까요"로
   멈추면 다음 event까지 며칠이고 묻는 자가 없다 — 정지를 붙드는 이유 그 자체다. 기각: 답의 끝을 읽어 일이 남았는지
   판정하기 — 산문을 기계 신호로 읽는다.
4. **미뤄진 물음은 heartbeat의 timer를 탄다.** arm이 넘기는 간격과 nonce만 다르다: 30분, 그리고 `ask-`로 시작하는 nonce — fire가
   그것으로 audit과 물음을 가른다. 새 turn 끝이 앞선 timer를 물리므로 대화가 이어지는 동안 울리지 않고, 대화 하나에
   물음은 많아야 하나다. 30분인 이유: 대화 속의 멈춤보다 길고, prompt cache가 식거나(1시간) idle compaction이 context를
   가져가기(약 54분) 전이다 — 이 request는 아직 싸다.
5. **깨울 것이 없으면 사람의 turn도 붙든다.** 그 사실은 화면 앞의 사람이 가장 먼저 알아야 할 것이고, 자는 동안에는 아무도
   모른다.

## Risks / Trade-offs

- [30분 뒤에 돌아와 읽는 사람은 답 아래에서 hold를 본다] → 물음을 잃는 것보다 낫다. 대화 하나에 한 번이다.
- [marker가 내려가지 않으면(module이 도중에 꺼짐) 모든 정지가 사람의 것으로 읽힌다] → 물음은 매번 30분 뒤에 온다. 잃지 않는다.
- [early access] → 표면이 바뀌면 marker가 서지 않고 0.75.0의 동작으로 돌아간다.

## Migration Plan

없다. 도는 loop도 plugin을 다시 실으면(`/reload-plugins`) 얻는다.
