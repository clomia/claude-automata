# question-waits-for-silence — design

## Context

timer는 arm된 nonce가 그대로면 울린다. nonce는 turn의 끝에만 바뀌므로 도는 turn은 timer에 보이지 않는다. 3시간짜리 heartbeat는
그것을 수용했다(드물고 해가 없다); 30분에서는 드물지 않다.

## Goals / Non-Goals

**Goals:** 물음은 도는 일에 끼어들지 않는다. 새 상태를 두지 않는다.

**Non-Goals:** heartbeat의 fire — 끝을 남기지 않고 멎은 turn까지 깨우는 것이 그 일이라, turn이 열렸다는 사실로 물러나서는 안 된다.

## Decisions

1. **gauge의 표시가 이미 답을 가지고 있다.** 새 turn이 열릴 때마다 gauge는 사람의 표시를 다시 쓰거나 거둔다. 그러므로 표시가
   없거나 nonce보다 새것이면 그 뒤로 turn이 열린 것이다. 물음의 timer는 gauge가 도는 자리에서만 서므로 기댈 것이 늘지 않는다.
   기각: main의 tool batch 시각 — 첫 tool이 아직 돌고 있는 turn과 tool 없는 turn을 놓친다.

## Risks / Trade-offs

- [사람이 끊은 turn은 끝을 남기지 않아 그 물음이 다음 turn의 끝까지 미뤄진다] → 끊은 사람이 화면 앞에 있다.
