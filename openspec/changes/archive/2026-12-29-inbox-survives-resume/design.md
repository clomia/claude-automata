# inbox-survives-resume — design

- **되돌리기는 동기 hook이다.** SessionStart의 동기 hook은 첫 prompt보다 먼저 끝난다. 비동기면 빠른 첫 turn의 정지가 앞설 수 있고, 그
  순서의 실수는 조용한 유실이다.
- **듣기는 `asyncRewake`다.** 정지마다 남기는 그 timer를 그대로 쓴다. 두 hook은 나란히 돌아도 된다: 듣는 쪽은 5초 뒤에 처음 본다.
- **`_turn` 표시도 걷는다.** 죽은 process가 남긴 표시는 "turn이 돈다"는 뜻이라, 그대로면 듣는 쪽이 끝내 깨우지 않는다.
- **`resume`에만.** harness가 같은 session id로 돌아오는 때는 이것뿐이고, 그때 도는 turn은 없다.

기각: file에 받은 process를 적어 정지가 가리기 — 되돌릴 때를 여전히 따로 알아야 한다.
