# loaded-install — design

- 어느 install이 실리는지는 문서에 없고 `claude plugin list --json`에도 표시가 없다. hook의 환경에서 알 수 있는 것은 제 plugin의 root뿐이다. 그래서
  측정한 규칙을 옮겨 적는다(`docs/research/install-that-loads-2026.md`). 규칙이 표류하면 알림 한 줄이 틀릴 뿐이다.
- 기각: 가장 새 version을 고르기 — 옛 install이 목록의 첫째면 도는 것은 그것이고, 그때 침묵한다.
- 기각: `update`가 실리지 않는 row까지 걷기 — 다른 repository의 등록을 지우는 일이고, 그 row는 다음 session이 다시 만든다.
