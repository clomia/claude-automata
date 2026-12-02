# land-checks

## Why

tx 0.19.0의 `land`는 실패한 pull request를 병합할 수 있다. draft로 열어 ready로 바꾸는 PR의 head에는 run이
둘 쌓인다 — `opened`(gate된 job skipped)와 `ready_for_review`(실제 결과). `land`가 쓰던 `gh pr checks`는
이름마다 `startedAt`이 늦은 check를 고르는데, 건너뛴 job은 그 run이 끝난 무렵으로 찍혀 실제로 돈 job보다
늦을 수 있다: 실패가 `skipping`에 가려진다(이 repo의 PR에서 관측 — 성공한 job이 `skipping`으로 보고됐다).
또 fix를 push한 직후에는 GitHub가 이전 head의 check를 돌려줘, 고친 transaction이 거부됐다.

## What Changes

- `land`가 check rollup 전체를 읽고, workflow마다 run id가 가장 큰 run만 판정한다. workflow가 만들지 않은
  check는 각각 판정한다.
- push한 head가 GitHub에 보일 때까지는 판정하지 않는다. push 뒤에도 ready 뒤처럼 새 run의 등록을 기다린다.
- `land`가 도는 check를 스스로 기다린다(최대 9분). 그 뒤에도 돌고 있으면 exit 3.

## Capabilities

### New Capabilities

(없음)

### Modified Capabilities

- `tx-stack`: "Landing waits for the stack's checks" — 판정 대상(workflow별 최신 run, push한 head)과 기다림.

## Impact

- `plugins/tx/src/stack.py`, tests, skill `close`, `references/ci-gate.md`, README. Version 0.19.0 → 0.19.1.
- `docs/research/github-stacked-pr-2026.md`, `MEMORY.md`.
