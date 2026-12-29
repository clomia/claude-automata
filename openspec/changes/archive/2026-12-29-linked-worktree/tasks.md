# Tasks

## 1. 여닫는 자리

- [x] 1.1 `open_tx.py` — 남길 것이 없는 checkout에서 연다. 검증: linked worktree의 네 자리(detached·새 branch·제 commit·열린
  transaction) test.
- [x] 1.2 `stack.py` — base를 남이 쥐고 있으면 detach로 끝난다. 검증: linked worktree에서 하나를, 이어 stack 하나를 land하고
  base를 쥔 worktree가 그대로임을 보는 test.
- [x] 1.3 `repo.py` — 진 fetch 경합은 다시 한다. 검증: 경합과 그 밖의 실패를 가르는 test, 여덟 worktree의 동시 open.
- [x] 1.4 `plugins/tx/README.md` — 여는 자리와 linked worktree에서의 끝. 검증: 옛 문구("from the base branch")가 남지 않는다.
- [x] 1.5 version 0.24.0 — `plugin.json`·`pyproject.toml`·`uv.lock`.
