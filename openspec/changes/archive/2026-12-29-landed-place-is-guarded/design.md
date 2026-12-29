# landed-place-is-guarded — design

## Context

guard는 hot path라 network 없이 local git 질의 몇 번으로 판정한다. "plain detached는 조사 상태"라는 기존 판정은 옳다 — 막으면
bisect 중의 편집이 막히고, 처방인 `/tx:open`도 거기서는 답이 아니다.

## Goals / Non-Goals

**Goals:** tx가 만든 자리만 가린다. 새 상태 file을 두지 않는다.

**Non-Goals:** 손으로 detach한 worktree의 첫 transaction 앞. 거기는 tx가 세운 자리가 아니다.

## Decisions

1. **그 자리는 git의 HEAD 기록이 말한다.** worktree마다의 reflog 마지막 줄이 `checkout: moving from tx-… to origin/<base>`면 land가
   — 또는 같은 이동을 손으로 한 사람이 — 세운 자리고, 그 뒤의 어떤 이동도 commit도 그 줄을 바꾼다. 기각: land가 남기는
   marker file — git이 이미 적는 것을 다시 적는다. 기각: "HEAD가 base 안에 있으면 닫힌 자리" — 옛 commit의 조사를 막는다.
2. reflog를 끈 repository에서는 종전처럼 침묵한다.

## Risks / Trade-offs

- [detached에서 git 질의가 하나 는다] → branch 위의 편집은 그대로다.
