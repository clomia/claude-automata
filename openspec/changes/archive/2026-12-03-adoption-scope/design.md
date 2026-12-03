# Design — adoption-scope

## Context

#171·#173의 update 경로는 session 시작의 hook(version-up)과 `init`으로 이뤄진다. hook은 `claude plugin list
--json`에서 session에 닿는 설치본(user·managed scope와 그 directory에 고정된 것)을 읽고, `init`이
`~/.local/share/claude-automata/converged.json`에 남긴 기록에 댄다. 실측(2.1.335, 이 machine):

- user scope 설치본이 있는 machine의 아무 git repository에서 hook은 "its plugins changed since this
  repository last converged"를 낸다 — 기록이 없으므로.
- 수렴한 repository의 linked worktree에서도 같다: 기록의 key가 `--show-toplevel`이다.
- settings가 marketplace의 plugin을 켠 directory에서 session을 열면 harness가 그 경로의 project scope
  설치본을 스스로 만든다(`lastUpdated`는 그 순간) — key를 고쳐도 시각 비교는 worktree마다 깨진다.

## Goals / Non-Goals

**Goals:** 안내가 session이 앉은 자리에 대해 참일 것. 채택하지 않은 repository가 update를 계기로 채택되지
않을 것. 그 자리의 사용자도 한마디로 machine을 올릴 수 있을 것.

**Non-Goals:** 채택하지 않은 자리에서 machine 도구의 뒤처짐을 탐지하는 것 — plugin만 손으로 올린 machine의
도구는 쓰는 순간 runner가 말한다. 종전 기록의 이행 — 읽히지 않는 기록은 기록 없음이다(기존 계약).

## Decisions

1. **채택의 술어는 repository 자신의 settings다.** git 최상위의 `.claude/settings.json`·`settings.local.json`이
   `…@claude-automata`를 켰는가. init이 쓰는 것이고 project·local scope 설치가 쓰는 것이다. 설치 기록부의
   `projectPath`는 술어가 못 된다 — harness가 worktree마다 스스로 만든다. user settings는 machine의 것이다.
2. **`update`는 init의 부분집합이다, 다른 구현이 아니다.** `cli.machine(root | None)`이 도구·Claude Code·plugin
   단계를 돌고, init은 그 앞뒤에 settings와 기록을 둔다. `ensure_plugins(None)`은 install 단계를 건너뛰고,
   회수는 user scope만, 다른 repository의 실패는 종전대로 "그곳에서 마칠 일"이다.
3. **기록은 version, 비교는 "session이 더 새로운가"다.** init은 최신화한 catalog가 발행하는 version을 남긴다.
   hook은 session의 plugin 가운데 기록에 없거나 기록보다 새 것이 있으면 뒤처졌다고 본다. 같거나 낮은 것은
   이 판정의 일이 아니다(낮은 것은 발행본 비교가 잡는다). 두 component가 설치본 선택 규칙을 공유할 필요가
   없다 — init은 catalog만, hook은 제 session만 본다. catalog를 못 읽은 init은 기록을 쓰지 않는다.
4. **key는 repository의 home이다.** `git rev-parse --git-common-dir`가 `.git`이면 그 부모(main working
   tree), 아니면 그 directory 자신. init과 hook이 각자 계산하고 test가 실제 worktree로 둘을 묶는다.
5. **0.6.0이 남긴 이행의 틈.** 0.6.0의 hook은 다음 update도 init으로 처방한다 — 채택하지 않은 repository에서
   동의하면 한 번은 init이 돈다. kit이 닿을 수 있는 유일한 자리는 그 agent가 다시 읽는 INSTALL.md다:
   update가 채택한 repository의 것임을 문서 머리에 적는다. init 자체는 가를 수 없다 — 그 자리에서의 init은
   채택의 정의다.

## Risks / Trade-offs

- 수렴했던 repository가 한 번 더 안내를 듣는다(시각 기록 → 기록 없음). → 다음 init이 고쳐 쓴다; shim을
  두지 않는다.
- root package만 바뀌고 plugin version이 그대로인 release는 이 계기에 잡히지 않는다(종전과 같다).
