# Design — first-session-plugins

## Context

새 clone의 첫 session에서 kit의 것으로 돌 수 있는 것은 commit된 settings뿐이다 — plugin도, version-up도, uv로 도는
CLI도 아직 없다. 실측(2.1.357, 격리된 machine, 방법과 수치는 `docs/research/project-plugins-first-session-2026.md`):

- `SessionStart` hook이 설치한 plugin은 그 session에 실리고, 동기 hook이라 먼저 친 prompt도 설치를 기다려 skill·
  hook·안내를 모두 갖고 나간다. 새 machine 약 7초, 그 machine의 다음 clone 약 2초, 갖춘 checkout 0.7초.
- 보통의 `claude plugin install`은 machine의 catalog를 먼저 최신화한다. `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`
  아래에서는 하지 않고(문서화된 예외), catalog가 이미 있으면 network 없이도 설치된다.
- project scope 설치는 이미 `true`인 key를 다시 쓰지 않지만, `false`인 key는 `true`로 바꾸며 파일을 통째로 다시 쓴다.

## Goals / Non-Goals

**Goals:** 새 machine·새 clone의 첫 session이 사람의 손 없이 온전할 것. 갖춘 checkout의 session 시작이 느려지지 않을 것.
도는 환경, 추적 파일, 사용자 settings를 하나도 바꾸지 않을 것.

**Non-Goals:** machine의 수렴 — 도구(uv·gh·Node.js·repomix)와 기록 — 을 session 시작에 하는 것. 새 machine의 첫 session은
이제 version-up이 실리므로 그 안내를 듣고, 사람의 한마디로 수렴한다.

## Decisions

1. **hook이 설치한다 — 알리기만 하지 않는다.** "사람의 말 없이는 아무것도 바뀌지 않는다"가 막는 것은 도는 환경이
   운영자 모르게 바뀌는 일이다. 없는 plugin에는 바뀔 환경이 없고, 말은 이미 있었다: 채택(commit된 settings)과 folder
   신뢰. 2.1.349 전의 harness가 스스로 하던 일이기도 하다. 알리기만 하면 첫 session은 여전히 gate 없이 시작하고,
   harness가 그 session에 실어 줄 수 있는 것을 두고 사람에게 한 단계를 더 시킨다.
2. **catalog를 옮기지 않는 것이 1의 경계다.** 옮겨진 catalog는 다른 repository의 옛 설치본을 load 불가로 남길 수 있다
   (정본: update 결정). 그래서 새 clone은 machine이 수렴한 그 version을 받고, 더 새 것이 있으면 version-up이 평소처럼 말한다.
3. **설치 대상은 "여기 없는 것 ∩ 이 settings가 켠 것"이다.** 앞은 `plugin list --json --available`의 `available` — harness가
   user scope 설치와 linked worktree를 스스로 셈해 준다 — 뒤는 settings 파일. host가 `false`로 둔 plugin과 아직 켜지
   않은 새 plugin이 빠지므로, 설치가 추적 파일을 쓸 일이 구성상 없다. 출력의 모양이 표류하면 교집합이 넓어져 이미 있는
   것을 다시 설치하려 들 뿐이다(idempotent).
4. **hook은 settings 안의 한 줄이다.** 기대는 것은 `claude`와 POSIX 도구뿐이다. `uvx claude-automata …`는 uv가 없는
   machine에서 아무 말도 못 하고(그 안내는 version-up의 몫인데 그것이 실리지 않는다) session마다 PyPI에 묻는다.
   `.claude/`의 script 파일은 init이 소유하고 판정할 표면을 하나 더 만든다.
5. **CI와 cloud session은 뺀다** (`CI`·`CLAUDE_CODE_REMOTE`). 둘은 매번 새 machine이라 설치가 실행마다의 비용이 되고, 지금
   kit 없이 도는 환경을 소비자 모르게 바꾼다. `claude -p`는 빼지 않는다: 남는 machine의 무인 worker가 바로 gate가
   조용히 빠지던 자리다.
6. **init은 그 handler 하나만 소유한다.** hook은 list라 key가 없으므로 정체는 command 안의 문구
   (`claude plugin marketplace add clomia/claude-automata`)다. host의 hook은 같은 group에 섞여 있어도 남는다. 기록은
   `hooks: [[event, 문구, group]]`으로 싣고, 판정은 "그 문구를 가진 handler를 제 group에 홀로 두면 정확히 그 group 하나"다.
   그래서 문구가 바뀐 release는 옛 것을 걷고 새 것을 쓴다.

기각: **user scope 설치**(이슈의 1안) — 첫 clone은 고치지 못하고, 채택하지 않은 모든 repository의 session에 version-up을
싣고, 사용자 settings를 쓴다. **`CLAUDE_CODE_SYNC_PLUGIN_INSTALL`** — `-p`에만 듣는다. **plugin을 repository에 싣기**
(`.claude/skills/`나 상대 경로 marketplace) — 모든 소비자의 history가 kit의 사본을 진다.

## Risks / Trade-offs

- session 시작마다 `claude`가 두 번 뜬다(0.7초) → version-up의 hook(0.75초)과 병렬이라 기다림은 늘지 않는다.
- 설치를 사람이 누르지 않으므로, harness가 설치 때 보이는 plugin의 permission 안내를 보지 못한다 → folder 신뢰가 이미 이
  repository의 code 실행을 허락한 뒤이고, 설치와 활성은 harness가 한 줄로 말한다. 신뢰가 곧 설치의 동의가 된다는 것은
  이 change의 결정이다.
- network 없는 새 machine → hook이 CLI의 이유를 그대로 보이며 실패하고, session은 계속되고, 다음 시작이 다시 시도한다.
- `claude`가 PATH에 없는 환경 → 같은 자리에서 실패로 보인다. 그 환경에서는 kit이 원래 돌지 않는다.
- 이미 채택한 repository는 init을 한 번 더 돌리고 commit해야 한다 → version-up의 안내가 그 일을 부른다.
