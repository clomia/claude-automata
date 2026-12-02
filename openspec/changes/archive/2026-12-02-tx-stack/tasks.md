# Tasks — tx-stack

## 1. tx

- [x] 1.1 `repo.py`: branch 기록(`branch_note`·`note_branch`·`is_parked`·`parked_branches`), remedy의
      `--update-refs`
- [x] 1.2 `stack.py`: `park`·`land`(publish·draft PR·stack·label·ready·check·`merge-async`·settle), `__main__.py`
- [x] 1.3 `open_tx.py`(parked 위에서 열기), `protect.py`·`commit_guard.py`(parked = 닫힘), `state.py`(안내)
- [x] 1.4 `seed.py`: gate 오배선 보고
- [x] 1.5 skills `close`·`open`, `references/ci-gate.md`, README
- [x] 1.6 Tests + version 0.18.2 → 0.19.0

## 2. 이 repo

- [x] 2.1 `.github/workflows/test.yml`: gate와 event type, base의 push trigger 제거
- [x] 2.2 root `ARCHITECTURE.md` 결정 기록, `docs/research/github-stacked-pr-2026.md`

## 3. Verification

- [x] 3.1 tx `pytest` + `ruff` green, root `pytest` green, `openspec validate --strict` green
- [x] 3.2 live: scratch repo에서 구현된 entry로 lone land · 3단 stack(둘째 light) · lone light — gate된 job은
      각각 한 번·top에서 한 번·0번 돌았고, 셋 다 병합과 정리까지 끝났다. commit headline이 title과 다른
      transaction(혼자 · 2단 stack)도 title로 land됐다
