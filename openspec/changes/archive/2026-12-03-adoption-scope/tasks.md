# Tasks — adoption-scope

## 1. version-up

- [x] 1.1 `repository`(root·home)·`adopted`·`unconverged`(version 기록), 자리에 따라 갈리는 `work`, tests
- [x] 1.2 version 0.6.0 → 0.7.0

## 2. init

- [x] 2.1 `cli.machine`·`update`, repository 없이 도는 `ensure_plugins`·`update`·`retire`, 자리별로 묶은 줄, tests
- [x] 2.2 `home`·version을 남기는 `record_convergence`, hook과의 binding test(실제 worktree)
- [x] 2.3 root version 0.10.0 → 0.11.0

## 3. 문서

- [x] 3.1 `INSTALL.md`, `ARCHITECTURE.md`

## 4. Verification

- [x] 4.1 실제 설치 기록·catalog로: 이 repository, 그 linked worktree, 채택하지 않은 repository — 기록 전,
      기록 후, plugin이 움직인 뒤
- [x] 4.2 실제 session(2.1.335): 채택했으나 수렴하지 않은 repository의 startup·resume에서 사람의 줄과 agent의 말
- [x] 4.3 격리된 config의 실제 CLI로 `update`: repository 밖에서, 아무것도 설치하지 않고 끝난다
- [x] 4.4 다섯 project의 `pytest`·`ruff`, `openspec validate --strict`
