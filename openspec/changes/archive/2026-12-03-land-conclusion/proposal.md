# land-conclusion

## Why

harness와 GitHub이 움직인 두 자리에서 tx가 낡은 전제로 답하고 있었다.

- **land가 끝난 check를 영영 기다린다.** GitHub의 rollup이 끝난 job을 `status: IN_PROGRESS`·`conclusion:
  SUCCESS`로 보고한 일이 있었고(2026-12-03, run은 completed/success), status를 읽는 land는 그 PR에서 매번
  "still waiting"으로 돌아왔다. 사람이 run을 다시 돌려야 풀렸다.
- **compaction한 subagent가 rebase를 권유받는다.** Claude Code 2.1.323부터 compaction 뒤의 SessionStart가
  subagent에게도 온다(`agent_id`를 싣고). branch-state-warn은 event를 읽지 않고 답해서, worker·verifier가
  round 한가운데서 "rebase하라"·"transaction을 열라"를 듣는다 — round 중 rebase 금지라는 생태계 계약에 어긋난다.

## What Changes

- land는 check run을 conclusion으로 판정한다. conclusion이 없을 때만 기다린다.
- branch-state-warn은 `agent_id`가 실린 event에 답하지 않는다.
- test의 GitHub stand-in이 끝나지 않은 check를 실제 모양(`conclusion: ""`)으로 낸다.

## Capabilities

### New Capabilities

(없음)

### Modified Capabilities

- `tx-stack`: land가 check를 판정하는 기준.

## Impact

- `plugins/tx/src/stack.py`(`checks`), `src/state.py`(`main`), `src/sync.py`(주석), tests. tx 0.22.0 → 0.22.1.
- `docs/research/github-stacked-pr-2026.md`, root `ARCHITECTURE.md`, `plugins/tx/README.md`.
