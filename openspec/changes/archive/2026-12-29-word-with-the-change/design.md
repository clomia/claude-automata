# word-with-the-change — design

- **시작에는 어떤 guard도 말하지 않을 것만 남는다**: 오래 열린 transaction, base보다 뒤처짐, 멈춘 rebase, 풀리지 않는 base.
- Bash로 고치는 file은 편집 guard가 보지 못하고 commit guard가 잡는다. 그때 `open-tx`는 깨끗한 tree를 청하므로 stash 한 번이 든다. 시작의
  말이 그것을 막아 왔는지는 재지 않았다. 드문 한 번의 값이 모든 시작의 값보다 싸다.

기각: 끄는 스위치 — 두 번 말하는 것은 누구에게도 필요 없다.
