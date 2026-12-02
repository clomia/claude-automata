# Tasks — land-checks

## 1. tx

- [x] 1.1 `stack.py`: rollup 전체에서 workflow별 최신 run 판정, push한 head 대조, push 뒤 등록 대기, 자체 대기
- [x] 1.2 Tests(run 둘을 가진 head, 가려진 실패, 취소된 앞 run, push 직후의 낡은 head) + version 0.19.0 → 0.19.1
- [x] 1.3 skill `close`, `references/ci-gate.md`, README

## 2. Canon

- [x] 2.1 `docs/research/github-stacked-pr-2026.md`(가림과 push 직후 조회), `MEMORY.md`

## 3. Verification

- [x] 3.1 tx `pytest` + `ruff` green, `openspec validate --strict` green
- [x] 3.2 live: scratch repo에서 gate된 job이 실제로 실패하는 transaction — `land`가 거부했고, fix commit 뒤 같은
      call이 새 head의 run을 기다려 병합했다
