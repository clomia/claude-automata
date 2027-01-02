# failed-turn-ends — design

- 표시를 쓰는 gauge가 `turn.complete`에서 거둔다. 엔진은 그 handler가 끝나야 다음 turn을 연다(`docs/research/failed-turn-end-2027.md`).
- 기각: StopFailure의 command hook에서 거두기 — 대기하던 글이 연 다음 turn의 첫 request보다 늦게 끝나 그 turn의 표시를 지운다.
- 기각: 정지의 것까지 gauge로 옮기기 — gauge는 early access 위에 있다. 끝을 말해 주지 않게 되면 쉬는 loop가 모두 귀를 닫는다.
- 거절된 깨움이 쥔 file은 `.taken-`으로 남아 다음 정지가 거두고, 그 글은 대화에 남아 다음 turn이 읽는다. 그래서 한도가 풀리기 전에는 file 하나에 거절된
  request 하나가 전부다.
- 사람이 끊은 turn의 표시는 전처럼 남는다.
