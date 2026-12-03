# Design — compaction-gauge

## Context

엔진은 compaction 지점을 일곱 출처에서 정한다(환경변수·설정·계정·experiment·model 기본값·미인식 model·
`auto`). 그중 둘은 server의 것이고 기본값은 release가 옮긴다 — 설정을 해석하는 길은 틀려도 오류가 없다.
hooks module은 엔진 자신의 수치를 준다: `$.session.usage({ breakdown: 'summary' })`의
`autoCompactThreshold`, `turn.step`이 주는 매 request의 `usage`(main·subagent). 실측(2026-12-03, 2.1.334·
2.1.335)은 `docs/research/compaction-gate-2026.md`에 있다.

## Decisions

1. **gauge는 표시를 남기는 손 하나다.** 판정("6만 token 안")은 module이 하고, 그 결과는 PreCompact가 이미
   쓰는 `compacting_{agent}` 표시로 전한다. hook은 표시를 보고 지시를 보내고, compaction이 끝나면 지운다 —
   기존 그대로다. 그래서 낡을 수 있는 상태가 없다: gauge가 죽으면 새 표시가 없을 뿐이다.
   - 기각: module이 수치를 파일에 적고 hook이 견주는 길 — 매 request의 file write, 죽은 module이 남긴 수치의
     소비 규칙, loop agent의 파일 청소가 따라온다.
   - 기각: module이 지시를 직접 전달하는 길(`$.session.append`) — 문구와 loop 상태의 home이 둘이 된다.
2. **관측을 대체하지 않는다.** interface는 early access다. 대체하면 interface가 바뀐 release에서 모든 cycle이
   PreCompact의 예고로 내려앉는다; 남기면 그 release의 동작은 이 변경 이전과 같다. interface가 안정을
   약속하면 관측(transcript reading·기준 학습)을 지운다.
3. **폭(60,000)은 두 언어에 있다.** module이 판정하므로 module에 있어야 하고, 관측도 같은 폭을 쓴다. test가
   둘을 묶는다 — armed marker와 표시의 이름, agent id의 file-name 규칙도 같이.
4. **gauge는 main의 model에만 말한다.** `$.session.usage()`는 session의 수치다. 같은 model의 subagent는 같은
   지점에서 compact됨을 실측했고, 다른 model은 관측에 맡긴다.
5. **수치의 건전성은 폭으로 본다**: 폭보다 크지 않은 기준은 기준이 아니다(단위가 바뀐 값을 거른다).
6. **module의 실패는 삼킨다.** 엔진도 실패한 hook을 건너뛰고 request의 결과를 두지만(실측), module이 먼저
   제 오류를 잡는다 — 관측이 대신 일하므로 알릴 것이 없다.

7. **표시를 확정하는 것은 PreCompact다 — 모든 agent에 대해.** gauge는 agent의 종류도 올 compaction의 종류도
   모른 채 미리 남긴다. 종전의 PreCompact entry는 loop agent(advisor·narrator)에서 표시를 건드리지 않고
   끝났다 — gauge가 남긴 표시가 수동·idle compaction을 지나 기준 학습으로 들어갈 수 있었다(verify 지적).
   entry가 표시를 세우거나 거둔 뒤에 loop agent를 가른다.

## Risks

- interface 변경이 조용할 수 있다(field가 사라져 `undefined`) — gauge는 표시를 남기지 않고 관측으로
  degrade한다. 탐지는 project의 harness 의존 감사(기술 risk 6)의 몫이다.
- agent 정의가 `autoCompactWindow`를 낮춘 subagent는 session의 기준보다 일찍 compact된다 — gauge의 표시가
  늦거나 없고, PreCompact의 표시가 받는다.
- 비용: armed session의 request마다 약 9ms(armed가 아니면 약 2ms).
