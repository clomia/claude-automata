# land-follows — design

## Context

See proposal.md — Why. landing은 base를 쥔 다른 worktree를 옮기지 않는다: 그 자리의 session 밑에서 file이 바뀐다.

## Goals / Non-Goals

**Goals:** 그 변화를 바라는 repository만 얻는다. 그 자리의 작업은 잃지 않는다.

**Non-Goals:** base가 아닌 것을 쥔 worktree.

## Decisions

1. **설정은 git config다.** 묻는 자는 landing하는 agent가 아니라 그 checkout의 주인이고, 한 번 정하면 모든 worktree의 landing이 읽는다. 기각:
   `land`의 flag — 매번 기억해야 한다.
2. **`merge --ff-only`에 맡긴다.** 덮어쓸 것이 있으면 git이 거절한다. landing은 이미 끝났으므로 거절은 실패가 아니라 한 줄의 고지다.
3. **기다림은 flag다.** 부르는 쪽의 시간 한도는 부르는 쪽만 안다.

## Risks / Trade-offs

- [그 자리에서 도는 session이 읽던 file이 바뀐다] → 그것을 청하는 설정이다.
