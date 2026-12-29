# landed-leaves-nothing — design

- **지녔던 적은 reflog가 안다.** 닫기 전의 rebase와 amend가 commit을 바꾸므로 조상인지로는 가를 수 없다. 원격의 끝이 이 branch의 reflog에
  있으면 거기 있던 것은 모두 이 transaction을 거쳤다. 없으면 남이 얹은 것이라 두고 말한다. 지우는 push는 본 그 commit에 묶는다.
- **제 이름만 본다.** 다른 이름으로 push한 것이 이 transaction의 것인지 tx는 알 수 없다.
- **archive를 걷는 때는 다음 archive다.** land하는 commit이 글을 지녀야 하므로 같은 transaction에서는 걷을 수 없고, 그 밖의 때에는 openspec을
  건드리지 않는 transaction에 무관한 삭제가 섞인다. 나란히 연 둘이 같은 것을 걷어도 충돌하지 않는다.
- **스위치는 추적되는 곳에 있다.** `tx.baseFollows`는 clone의 일이라 git config다. 무엇이 tree에 남는지는 repository의 일이라
  `.claude/settings.json`의 `env`다: clone마다 정할 것이 없다.

기각: 모두에게 켜기 — 받아 온 역사를 청하지 않은 repository에서 지운다. squash에서 글을 빼기 — 그러면 어느 commit도 그것을 지니지 않는다.
