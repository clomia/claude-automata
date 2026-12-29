# checked-before-published — design

- **닫는 순간의 tree가 병합될 tree다.** publish는 base 위로 rebase된 깨끗한 tree만 지난다. CI가 보는 merge commit과 내용이 같다.
- **검사는 한 벌이다.** 형식 검사는 workflow에 든 script를 꺼내 돌리고, 비교할 base만 환경으로 준다.
- **표시는 pull request의 본문에 있다.** `opened` event가 이미 싣고 오는 것이어야 한다: label은 그 뒤에 붙는다. 본문을 지우면 검사가 돈다.
- **npx가 없으면** 검사했다고 적지 않고 GitHub에 맡긴다. openspec 없이 land하는 길을 막지 않는다.
- 남는 틈: tx의 pull request에 손으로 더 push하고 손으로 병합한 것. 다음 닫기의 검사가 tree 전체를 보므로 거기서 드러난다.

기각: workflow를 없애기 — tx를 지나지 않는 변경은 아무도 보지 않게 된다. commit status를 직접 올리기 — token에 권한이 하나 더 든다. job 둘을 하나로
합치기 — 필수 검사의 이름이 바뀌어 모든 ruleset을 고쳐야 하고, 값은 반만 준다. 자체 runner — machine이 켜져 있어야 land할 수 있다.
