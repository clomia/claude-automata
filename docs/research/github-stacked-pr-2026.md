# GitHub stacked pull request — tx의 series를 CI 한 번으로 land할 수 있는가

- Date: 2026-12-02
- Question: tx transaction의 단위(PR 하나·squash commit 하나)를 그대로 두고, 이어진 transaction들의 무거운 CI를
  한 번만 돌릴 수 있는가 — (1) stacked pull request가 personal account의 repo와 tx의 ruleset 아래에서 동작하는가.
  (2) workflow가 stack의 top에서만 job을 돌릴 수 있는가. (3) stack 전체가 한 번에, transaction마다 squash commit
  하나로 병합되는가. root 정본 결정 기록 "tx의 닫힘은 land 아니면 park다"의 전제.
- Method: personal account(유료 plan)의 private scratch repo 하나. ① probe workflow — `pull_request`의 type
  여덟(opened·synchronize·reopened·ready_for_review·converted_to_draft·labeled·unlabeled·edited)에서 job
  `probe`가 action·draft·base·labels·`toJSON(github.event.pull_request.stack)`를 찍고, job `heavy`는 아래 gate
  식에서만 돈다. ② `gh api`로 Stacks REST API와 `merge-async`를 직접 호출. ③ tx의 ruleset과 같은 꼴(pull
  request 필수, required check `probe`·`heavy`, strict up-to-date) 아래에서 반복. ④ 구현된 tx의 `park`·`land`
  entry로 세 경로(혼자 land · 3단 stack · 혼자 light)를 돌리고, branch별 run의 job 결과를 `gh run view`로 확인.
  commit headline이 title과 다른 transaction으로 한 번 더(혼자 · 2단 stack). gate된 job이 실제로 실패하는
  transaction으로 한 번 더(거부 → fix commit → 같은 PR로 land).
  ⑤ 공식 REST 문서(pulls·stacks, 2026-12-02 fetch) 대조. gate 식:
  `!draft && !contains(labels, 'tx-light') && (stack == null || stack.position == stack.size)`.

## 발견

- ✅ **Stacks API는 personal account의 private repo에서 동작한다.** `GET repos/{o}/{r}/stacks`(`pull_request=N`으로
  그 PR의 stack만), `POST …/stacks {"pull_requests":[bottom…top]}` → 201, `POST …/stacks/{n}/add`. stack 번호는
  issue·PR과 번호 공간을 공유한다. stacked pull request는 2026-10-06에 GA됐다.
- ✅ **`opened` event는 stack도 label도 싣지 않는다.** 아래 PR의 head branch를 base로 연 draft PR의 `opened`
  payload: `draft=true`, `stack=null`, labels 빈 list. stack을 만드는 call은 어떤 workflow run도 일으키지 않았다
  (30초 관측).
- ✅ **`ready_for_review`는 둘 다 싣는다.** `gh pr ready` 뒤의 payload에 `stack {number, position, size}`와
  labels가 있고, `heavy`는 top(`position == size`)에서만 돌았다. `pull_request.base.ref`는 직계 부모 branch
  그대로다.
- ✅ **`if:`로 건너뛴 job은 required check를 만족시킨다.** ruleset 아래에서 stack 아래쪽 PR(`heavy` skipped)과
  `tx-light` label PR(`heavy` skipped) 모두 `mergeStateStatus` CLEAN이었다.
- ✅ **한 head에는 run이 여럿 쌓이고, `gh pr checks`의 이름별 선택은 실제 결과를 가릴 수 있다.** draft로 열어
  ready로 바꾼 PR의 head에는 `opened` run(gate된 job skipped)과 `ready_for_review` run(실제 결과)이 함께
  남는다(`gh pr view --json statusCheckRollup`에 둘 다). `gh pr checks`(gh 2.96)는 이름마다 `startedAt`이
  늦은 쪽을 고르는데, 건너뛴 job의 `startedAt`은 그 run이 끝난 무렵으로 찍힌다: 한 PR에서 skipped는
  09:28:19(완료 09:28:09), 실제로 돈 같은 이름의 job은 09:28:14에 시작해 SUCCESS — `gh pr checks`는
  `skipping`을 보고했다. 다른 PR에서는 skipped가 09:32:36, 실패한 job이 09:32:39라 `fail`이 보고됐다. 순서는
  timing에 달렸다. workflow run id는 뒤의 event일수록 크다 — workflow마다 run id가 가장 큰 run의 job만
  보면 실제 결과다.
- ✅ **끝난 job의 `status`가 뒤처져 보고될 수 있다.** 2026-12-03, 한 PR의 rollup이 job 하나를 `status:
  IN_PROGRESS`·`conclusion: SUCCESS`로 계속 보고했다 — 그 workflow run 자체는 completed/success였고, `gh run
  rerun`으로 run을 다시 돌린 뒤에야 풀렸다. 끝나지 않은 check의 `conclusion`은 빈 문자열이다(같은 날 표본:
  `QUEUED`·`""`). conclusion은 완료만이 쓴다 — status가 아니라 conclusion으로 판정하면 이 불일치에 묶이지
  않는다.
- ✅ **`opened`의 run은 몇 초 뒤에 만들어지고, 그때 PR이 이미 ready면 gate가 열린다.** draft로 연 직후 곧바로
  ready로 바꾼 PR 아홉 중 하나에서 두 run이 모두 gate된 job을 실행했다: timeline의 `ready_for_review`가
  09:43:09, 두 run의 생성이 09:43:12와 09:43:15였다. 나머지 여덟은 `opened` run이 skipped였다. draft를 끝내기
  전에 `opened`의 run이 check로 보일 때까지 기다리면 그 run은 draft를 본다.
- ✅ **push 직후의 PR 조회는 이전 head의 check를 돌려준다.** fix commit을 push하고 곧바로 조회하자 이전
  head의 실패가 그대로 보고됐다. `headRefOid`가 push한 commit이 될 때까지는 판정할 수 없다.
- ✅ **`merge-async` 한 번이 stack 전체를 병합한다.** `PUT pulls/{top}/merge-async {"merge_method":"squash"}` →
  202 `pending`(uuid) → 수 초 뒤 세 PR 모두 MERGED, base에 PR마다 squash commit 하나(제목 = PR 제목 + `(#n)`),
  아래에서 위 순서. `GET …/merge-async/{uuid}` → `{"status":"merged", …}`. remote branch는 남는다. 공식
  문서: "This is the required API for merging stacked pull requests. For a stacked pull request, the operation
  includes all open downstack pull requests." 혼자인 PR도 같은 call로 병합됐다.
- ✅ **squash commit의 제목은 repo 설정을 따른다.** 기본값 `COMMIT_OR_PR_TITLE`에서 commit이 하나인 PR은 PR
  제목이 아니라 그 commit의 headline으로 squash된다. headline이 title과 다른 commit 하나짜리 PR로 확인:
  혼자인 PR은 `merge-async`에 실은 `commit_title`대로 land됐고, stack은 설정을 `PR_TITLE`로 바꾼 뒤 두 PR이
  각자의 title로 land됐다(`commit_title`은 한 call이 여러 PR을 병합하는 stack에는 실을 수 없다).
- ✅ **strict up-to-date는 stack에도, 남은 PR에도 적용된다.** stack이 병합돼 base가 전진하자 따로 열려 있던 PR은
  branch를 갱신하기 전까지 병합이 거부됐다.
- ✅ **base가 전진한 뒤 top에서 `git rebase --update-refs origin/<base>` 한 번이 사슬 전체를 옮긴다.**
  force-with-lease push 뒤의 `synchronize`에서도 `heavy`는 top에서만 돌았다.
- ✅ **구현된 entry의 세 경로**(run은 PR마다 둘 — `opened`와 `ready_for_review`):
  - 혼자 land: `heavy`는 `opened` run에서 skipped, `ready_for_review` run에서 success — 한 번. 두 번째 `land`가
    병합하고 remote·local branch를 지웠다.
  - 3단 stack(둘째가 light): 아래 두 PR은 네 run 모두 `heavy` skipped, top은 `ready_for_review` run에서만
    success — stack 전체에 한 번. `land`가 세 PR을 병합했고 base에 squash commit 셋이 순서대로 남았다.
  - 혼자 light: 두 run 모두 `heavy` skipped — 0번. 병합됨.
- ✅ **merge queue는 대안이 못 된다.** organization 소유 repo에서만 쓸 수 있고, queue에 든 PR마다
  `merge_group` run이 돈다(공식 문서) — run 수가 줄지 않는다.
- ❓ GitHub Enterprise Server와 merge queue가 켜진 repo에서의 `merge-async` 동작은 보지 않았다. 공식 문서는
  `commit_title`·`commit_message`가 direct merge에서만 지원된다고 적는다 — stack 병합의 commit 본문은 repo의
  squash 기본값을 따른다.
- 🔶 Judgment: **gate는 job의 inline `if:`로 둔다.** 판정만 하는 별도 gate job은 run마다 runner 분을 쓴다(job
  단위 올림 과금). 식 하나를 job마다 되풀이하는 중복이 그 값보다 싸다.
- 🔶 Judgment: **모든 PR을 draft로 연다.** gate가 믿을 수 있는 첫 event가 `ready_for_review`이므로, 혼자 land하는
  transaction도 같은 경로를 탄다 — adopter의 workflow는 그 type을 반드시 실어야 하고, 싣지 않은 채 gate만 붙인
  workflow는 gate된 job이 영영 돌지 않는다.

재측정 방법: scratch repo에 위 probe workflow와 ruleset을 두고 Method ②–④를 그대로 — branch 셋과 `gh api` 호출
몇 번이면 재현된다.
