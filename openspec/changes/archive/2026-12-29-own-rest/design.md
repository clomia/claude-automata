# own-rest — design

## Context

See proposal.md — Why; 요구는 specs. own-end loop의 정지는 armed marker·`background_tasks`·anchor frontmatter의 순수
함수이고(ploop 결정 26), heartbeat의 arm은 같은 event를 받는 별도의 Stop hook이라 stop과 나란히 돈다. 실측(2.1.354,
`docs/research/session-wake-sources-2026.md`): 실행 중인 monitor는 plugin이 띄운 것이든 Claude가 띄운 것이든 정지
입력에 `type: "monitor"`·`status: "running"`으로 실리고, 줄마다 — 그리고 어떻게 끝나든 그 끝이 — turn을 연다. 예약된
wakeup은 `session_crons`에 실리고 idle session을 깨운다.

## Goals / Non-Goals

**Goals:** 쉬는 loop의 비용이 0이다 — 깨움 사이의 request 0. 할 일 없는 깨움은 답 하나다. 잠은 언제나 깨울 것이
지킨다. key 없는 anchor의 출력과 state 파일은 byte 그대로다.

**Non-Goals:** advisor loop의 쉼 — mission에는 완수가 있고 그 기다림은 background gate와 heartbeat의 것이다. 깨울 것의
옳음 — 살아 있는 monitor가 이 loop의 기다림을 듣는 것인지는 anchor의 작성자가 안다.

## Decisions

1. **선언은 anchor의 frontmatter key다 — 전역 행동이 아니다.** 깨울 것이 살아 있으면 모든 own-end loop를 쉬게 하는 길은
   기각했다: monitor는 다른 plugin이 다른 까닭으로 띄운 것일 수 있고, 그때 일을 남기고 멈춘 무인 worker가 되밀림도
   heartbeat도 없이 잠든다. 어떤 loop에 쉼이 있는지는 작성자의 사실이다. 값은 `own` 하나 — `end:`와 같은 말, 같은
   뜻이다: 그 판단을 ploop이 아니라 loop가 한다. 기각: `end:`의 새 값 — 끝과 쉼은 다른 사실이고, 구버전 plugin은 모르는
   `end:` 값에서 launch를 막지만 모르는 key는 지나친다.
2. **답은 tool 없는 turn이다.** 결정 24와 harness의 cap이 쓰는 선과 같다. hold가 `asked` marker를 세우고 main의 tool
   batch가 지운다: marker가 서 있는 정지는 물은 뒤로 아무 일도 하지 않은 정지다. 그래서 할 일 없는 event와 사람의 한마디는
   답 하나로 끝나고, 일을 한 turn은 한 번 물음을 받는다. 기각: 답의 정해진 글(token) — main의 산문을 기계 신호로 읽게
   되고, 사람과의 대화마다 round가 붙는다. 기각: 깨움마다 한 번 묻기 — 같은 까닭이고, 누가 연 turn인지는 정지 입력에
   없다. 규칙은 launch와 재정박의 notice가 말한다 — tool 없는 답이 쉼이라는 것을 아는 main의 침묵만이 답이다(결정 14의
   정보를 가진 신호).
3. **깨울 것은 정지 입력에서 센다: running monitor, 그리고 session cron.** monitor의 출처는 가리지 않는다 — 30분 안에 끝나는
   것도 그 끝이 turn을 열고, 그 turn의 정지가 다시 센다. 그래서 자는 동안 깨울 것이 사라지는 틈이 없고, 지켜볼 기계도
   필요 없다: 감시는 harness가 준다. 배열이 없으면(registry 도달 불가) 없는 것으로 읽어 붙든다. channel과 다른 session의
   message는 정지 입력에 없어 세지 못한다 — 그것만으로 깨는 loop는 예약된 wakeup 하나를 곁에 둔다.
4. **timer의 조건은 정지의 판정이 아니라 쉴 수 있는가다.** arm은 stop과 나란히 돌아 marker를 읽으면 경합한다. "쉼을
   선언했고, background를 기다리지 않고, 깨울 것이 살아 있다"는 event와 anchor의 함수라 경합이 없다. 그 조건에서 hold된
   정지는 turn이 이어져 다음 끝이 다시 판정하므로 timer가 필요 없다. nonce는 그때도 새로 쓴다 — 앞선 timer가 그것으로
   물러난다. API가 실패한 turn은 언제나 timer를 남긴다: 답한 것이 아니다.
5. **쉼은 상태가 아니다.** loop는 armed이고 anchor·guard·compaction 정비·재정박이 그대로다. `/ploop:on`은 marker를 지워 다음
   정지가 다시 묻는다.
6. **`rest:`는 loop의 종류다.** 개정으로 얻을 수 있으면 loop가 스스로 쉴 허락을 쓴다 — anchor의 작성자가 launch에 한 번
   정한다. rebalance brief의 문구는 그대로 둔다: key 없는 loop에게 모르는 key를 알릴 까닭이 없고, 거부의 사유가 말한다.

## Risks / Trade-offs

- [일이 필요한 event에 말로만 답하면 묻지 않고 쉰다] → 규칙을 아는 main의 답이다. 물음을 되돌리면 사람의 말마다 round가
  붙는다. 수용.
- [tool로 답한 대화 뒤에는 물음이 한 번 온다] → 일과 대화를 tool로 가른다. request 하나.
- [PostToolBatch가 죽은 harness에서는 marker가 지워지지 않아 한 번 물은 뒤로 묻지 않는다] → loop는 끝나지 않고 event마다
  깬다. 결정 24의 관용(판정하지 않는다)은 거짓 종료를 막는 것이라 여기 해당하지 않는다.
- [살아 있으나 아무것도 듣지 않는 monitor] → 기계가 알 수 없다. 작성자의 선언이 그 대가를 진다.

## Migration Plan

key 없는 anchor는 할 일이 없다. 도는 loop에 쉼을 주려면 `/ploop:off` 뒤에 key를 단 anchor를 다시 launch한다. 되돌림은 key를
걷는 것이다.
