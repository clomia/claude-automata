# Design — tx-stack

## Context

동기는 proposal.md의 Why, 실측은 `docs/research/github-stacked-pr-2026.md`. 설계를 구속하는 사실:

- GitHub stacked pull request: PR들이 base로 사슬을 이루고, `merge-async` 한 번이 top과 그 아래 전부를
  PR마다 squash commit 하나로 병합한다. workflow는 `github.event.pull_request.stack.{position,size}`를 읽는다.
- PR의 `opened` event에는 stack도 label도 실리지 않는다. `ready_for_review`에는 둘 다 실린다.
- `if:`로 건너뛴 job은 required check를 만족시킨다. `on:` filter로 건너뛴 workflow는 아무것도 보고하지 않는다.
- merge queue는 organization 소유 repo에서만 쓸 수 있고 run 수를 줄이지 않는다.

## Goals / Non-Goals

**Goals:**

- 이어진 transaction들의 gate된 check가 landing당 한 번 돈다.
- transaction의 단위는 그대로다: 자기 PR, 자기 squash commit, 자기 무결성 선언.

**Non-Goals:**

- adopter의 workflow를 tx가 소유하는 것 — gate는 문서이고, repo가 붙인다.
- stack 중간 commit의 개별 CI — landing의 기준은 top의 상태다.
- path 규칙에 의한 자동 생략.

## Decisions

### D1. park는 skill이 아니라 close의 끝이다

닫힌 상태의 조건은 land와 park가 같다(verify·archive·rebase·docs gate·commit). skill을 둘로 나누면 그 목록이
두 번 쓰인다. `tx:close` 하나가 조건을 한 번 말하고 끝 둘을 준다. 고르는 것은 agent다: 다음 transaction이
같은 series면 park.

### D2. 기계는 code가 한다 — `park`·`land`

push·draft PR·stack·label·ready·check 판정·병합·정리는 결정론이다. 종전 close는 agent가 `gh`를 손으로
돌렸지만 stack에서는 순서가 길고 틀리기 쉽다. 두 entry는 GitHub와 clone의 현재 상태를 보고 남은 것만
한다(멱등). `land`는 stack의 어느 PR이든 check가 끝나지 않았으면 exit 3으로 돌아온다 — 기다림은 agent의
turn에 둔다. 판정은 top만이 아니라 전원이다: 아래 PR이 들여오는 것에 대한 형식 check는 top의 check에 없다.

### D3. PR은 draft로 태어난다

`opened`의 payload로는 gate가 판정할 수 없으므로(stack·label 없음), PR을 draft로 열고 stack과 label을 맞춘 뒤
ready로 바꾼다. 혼자 land하는 transaction도 같다 — 경로가 하나다. ready 직후에는 새 run이 등록될 때까지
30초까지 기다린 뒤 check를 본다(등록 지연 실측 2–5초).

### D4. 사슬은 branch의 기록이다

`branch.<tx>.txparent`·`txremote`·`txparked`를 git config에 둔다 — branch가 지워지면 함께 사라진다. PR 번호는
적지 않는다: remote branch 이름으로 GitHub에 묻는다(정본은 GitHub다).

### D5. land는 rebase하지 않는다

닫힌 상태의 docs scan은 마지막 rebase 뒤여야 한다. base가 움직였으면 entry는 거부하고 remedy를 말한다 —
remedy에 `--update-refs`를 더해 parked branch들이 함께 옮겨진다.

### D6. light는 top이 대변한다

gate는 top에서만 돈다. 그래서 top의 label은 stack 전원이 light일 때만 남는다. 아래 PR의 label은 기록이다.
판단의 기준은 skill에 한 문장으로만 둔다: gate된 check가 그 변경의 올바름에 보탤 것이 없는가.

### D7. 병합은 `merge-async` 하나

혼자인 PR도 stack도 같은 call이다(공식 문서: stack 병합의 필수 API, lone PR도 받는다). squash commit의 제목은
transaction의 title이어야 한다 — 그런데 GitHub의 기본 설정(`COMMIT_OR_PR_TITLE`)은 commit이 하나인 PR을 그
commit의 headline으로 squash한다. 혼자인 PR에는 call이 `commit_title`을 싣고, stack에는 실을 수 없으므로(한
call이 여러 PR을 병합한다) repo 설정 `squash_merge_commit_title`을 `PR_TITLE`로 맞춘 뒤 병합한다. 맞출 수
없으면(권한) 거부하고 설정 자리를 말한다.

### D8. parked는 닫힌 것이다

edit·commit guard가 parked branch를 base처럼 막는다. 고칠 것은 그 위의 transaction이다. SessionStart가 parked
상태와 landing을 기다리는 branch를 알린다 — compaction 뒤에도 잊히지 않게.

### D9. gate는 문서와 lint다

seed가 소유하는 것은 memory-check뿐이다. gate는 `references/ci-gate.md`의 식이고, seed는 위험한 오배선
하나만 한 줄로 보고한다: `tx-light`로 gate하면서 `ready_for_review`에 돌지 않는 workflow — gate된 job이
영영 돌지 않아 stack이 검사 없이 land된다. gate를 붙이지 않은 repo에는 말하지 않는다(절약이 없을 뿐이다).

## Risks / Trade-offs

- [stack 중간의 commit은 개별로 검사되지 않는다] → landing의 기준은 top이다. base에 남는 최종 tree는 top에서
  검사된 tree다(up-to-date 필수 아래).
- [ready 뒤 run 등록이 30초보다 늦다] → 이전 run의 결과로 병합될 수 있다. 실측 지연의 여섯 배 이상을 잡았다.
- [stack API가 없는 환경] → park가 stack 연결에서 거부되고 이유를 말한다. 혼자 land하는 경로는 영향이 없다.
- [light의 남용] → label이 PR에 남는다. 판단은 agent의 것이고 기록은 사람의 것이다.
