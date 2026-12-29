# linked-worktree — design

## Context

See proposal.md — Why. 새 branch는 언제나 방금 fetch한 `origin/<base>`에서 잘리고 현재 HEAD에서 잘리지 않는다(park된
transaction 위는 예외다). 그러니 자리 검사가 지키는 것은 출발점이 아니라, 떠나는 자리에 끝나지 않은 일을 남기지 않는
것이다. land의 정리는 전 branch를 지우기 위해 어딘가로 옮겨 서야 한다.

## Goals / Non-Goals

**Goals:** base를 쥔 worktree가 어디든, 다른 worktree 여럿이 동시에 열고 끝까지 닫는다. base를 쥔 worktree의 branch와
file은 움직이지 않는다.

**Non-Goals:** worktree의 생성과 제거 — `git worktree`와 Claude Code(`--worktree`, EnterWorktree)가 준다. 다른 worktree의
base를 최신으로 옮기는 것 — 그 checkout을 쓰는 쪽의 일이다.

## Decisions

1. **열 수 있는 자리의 판정은 "HEAD가 `origin/<base>` 안에 있는가"다.** linked worktree인지 묻지 않는다 — base를 쥔 자리가
   아니어도 남길 것이 없으면 base와 같다. 그래서 detached와 `worktree-<name>`이 한 규칙에 든다. 기각: linked worktree의
   detached만 허용 — Claude Code가 만든 worktree가 여전히 막힌다. 기각: 어디서나 허용 — 제 commit이 있는 branch를 말없이
   떠난다.
2. **열린 transaction은 이름으로 가른다.** 방금 연 `tx-*`는 commit이 없어 1의 판정을 지나가므로, park되지 않은 `tx-*`는
   그보다 먼저 거절한다.
3. **land는 base를 쥔 worktree가 있는지 묻고(`for-each-ref`의 `worktreepath`) 있으면 detach한다.** 정리할 때 이 checkout은
   transaction 위에 있으므로 쥔 쪽은 언제나 남이다 — 경로를 견주지 않는다. 기각: switch가 실패하면 detach — 다른 까닭의
   실패를 성공으로 읽는다.
4. **fetch는 진 경합만 다시 한다.** 한 repository의 worktree들은 `refs/remotes/origin/*`를 나눠 쓴다. base가 움직인 뒤 여덟이
   동시에 열면 다섯에서 일곱이 `cannot lock ref`로 실패했고, 두 번째 fetch는 24번 가운데 24번 성공했다(실측 2026-12, git
   2.56). 그 밖의 실패는 한 번에 끝난다 — 끊긴 network를 기다리게 하지 않는다. land의 정리도 같은 fetch를 쓴다: 진
   채로 넘어가면 병합 앞의 base에 선다.

## Risks / Trade-offs

- [detach된 checkout에는 guard가 말하지 않는다 — plain detached는 조사 상태라는 기존 판정] → land의 출력이 다음
  transaction이 거기서 열린다고 말한다. bisect 같은 조사를 막는 것이 더 비싸다.
- [stack의 아래 branch를 다른 worktree가 쥐고 있으면 git이 삭제를 거부해 그 branch가 남는다] → 그 위에 열려면 그 자리에
  서 있어야 하므로 일부러 만들 때만 생긴다.
