# Design — ploop-rebalance

## Context

동기는 proposal.md의 Why. 설계를 구속하는 사실:

- anchor는 사용자의 의도이고 advisor의 판정 기준이다. loop가 제 목표를 스스로 고칠 수 있으면 완수의 문이
  무의미해진다.
- anchor는 세 겹으로 main의 context에 정박된다: `anchor.md`(advisor와 재정박의 소스), launch skill 본문의
  `<ANCHOR>`(compaction마다 다시 붙는다), compaction 뒤의 재정박. 둘째는 launch 때의 text로 고정이다.
- UserPromptExpansion은 사람이 친 command에만 fire한다. 호출된 skill 본문은 compaction마다 다시 붙는다.
- 무인 session에서 질문은 guard가 거부한다 — rebalance는 대화가 아니라 main의 판단으로 끝난다.

## Goals / Non-Goals

**Goals:**

- 중간 점검 요청을 손으로 쓰지 않는다. anchor file을 손으로 고치지 않는다.
- anchor 개정은 사람의 행위 아래에서만 일어나고, 기록에 남는다.

**Non-Goals:**

- 개정의 내용 판정 — 방향의 옳음은 사람의 몫이다(보고와 log가 근거를 남긴다).
- loop의 종류 전환 — 그것은 새 launch다.
- 자동 rebalance(주기·조건) — 부르는 것은 사람이다.

## Decisions

### D1. 권한의 근거는 타이핑된 command다

`rebalance_command` hook이 `amend_token`을 남기고, 개정 entry는 그 token이 있을 때만 듣는다. skill은
`disable-model-invocation`이라 model이 열 수 없다. token은 보안 경계가 아니라 protocol의 문이다 — data
directory는 bypass session에서 어차피 쓰인다. 문이 지키는 것은 "정식 경로로는 사람 없이 anchor가 바뀌지
않는다"이다.

### D2. 권한은 turn과 함께 끝난다

개정 한 번에 쓰이고, 쓰이지 않으면 turn을 끝내는 Stop이 거둔다. background를 기다리는 Stop은 거두지
않는다 — 검토를 subagent에 위임한 rebalance가 그 사이에 끝나면 안 된다. 그래서 Stop hook의 background
판정을 함수(`awaits_background`)로 꺼내 active 검사 앞에서 쓴다: paused loop의 정지도 권한을 거둔다.
시간 만료는 두지 않았다 — 상수 없이 "rebalance는 한 turn"이 전부다.

### D3. 개정은 runner의 CLI entry다

`"<plugin>/bin/ploop-hook" amend-anchor --data-dir D --session S <file>`. brief가 완성된 call을 싣는다(Bash
환경에는 plugin의 환경변수가 없다). 동기적이라 거부가 그 자리에서 main에게 닿고, main은 고쳐 다시 부르거나
보고에 반영한다. 기각: main이 `anchor.md`를 직접 고치는 길(검증·기록·marker가 다음 정지의 사후 탐지로
밀리고, 거부할 수 없다), Stop hook이 초안 file을 집어 가는 길(거부가 사용자 보고 뒤에 온다).

### D4. 종류는 불변, 나머지는 개정의 것

`end:`가 읽히지 않거나 anchor의 것과 다르면 거부한다 — own-end loop와 advisor loop는 기계가 다르다(결정
26). deadline을 포함한 나머지는 자유다: owner가 말한 개정은 "더 나은 방향"이고, 그것은 범위를 줄이는
것일 수도 있다. 그래서 "bar를 낮추지 마라" 같은 제약은 두지 않았다.

### D5. 옛 원문과의 공존

launch skill 본문의 `<ANCHOR>`는 지울 수 없다. `amended` marker가 서면 (a) 재정박은 개정본을 "launch
command의 text를 대체한다"고 밝혀 싣고, (b) 매 정지의 자기감사는 "amended anchor"라고 부른다. file 경로를
가리키는 pointer는 쓰지 않는다 — 정박은 text로 한다는 원칙 그대로다. 개정본은 rebalance turn(main이 직접
썼다)과 재정박으로 항상 context에 있다.

### D6. brief는 사실과 대상만

네 검토 대상, 존재하는 기록의 경로, "전략은 memory에 · anchor는 사용자가 끝에 원하는 것"이라는 구분, 개정
call, 보고. 검토 방법은 싣지 않는다. hook이 context로 배달한다 — skill 본문이면 compaction 뒤에 점검
지시가 되살아난다.

## Risks / Trade-offs

- [main이 anchor를 제 편한 쪽으로 고친다] → 사람이 연 turn에서만 가능하고, 보고와 log entry가 전문을
  남기며 advisor가 그 log를 읽는다. 내용의 옳음은 기계가 판정하지 않는다.
- [rebalance turn이 ESC로 끊기면 token이 남는다] → 다음 Stop이 거둔다. 그 사이의 개정은 같은 사람의
  세션에서 일어난다.
- [개정 뒤에도 옛 원문이 context에 있다] → D5. compaction 직후가 가장 헷갈리는 순간이고, 재정박이 그
  순간에 온다.
