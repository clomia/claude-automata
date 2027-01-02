# held-wake — design

- 붙들림은 엔진이 말해 주지 않는다: `prompt.submit`은 여느 때처럼 오고 turn만 없다(`docs/research/held-wake-2027.md`). 그래서 깨움을 보낸 쪽이 표시를
  남기고, gauge는 그 뒤로 main의 request가 있었는지만 본다.
- plugin의 prompt는 붙들리지 않는다. 글은 이미 대화에 있으므로 다시 싣지 않는다.
- 한도가 정말 서 있으면 깨움 하나가 거절된 request 하나로 끝나고, 그 끝이 다음 timer를 남긴다. 되풀이해 묻는 timer는 두지 않는다.
- 기각: 사람의 말로 내기(`asUser`) — 사람이 하지 않은 말이다.
- 기각: UserPromptSubmit마다 timer를 남기기 — 귀는 열리지만 turn은 열리지 않는다.
- 기각: 붙들린 것이면 무엇이든 열기 — 실패한 agent마다 거절된 request가 하나씩 는다.
