# Design — observed-convergence

## Context

기록(`~/.local/share/claude-automata/converged.json`)은 "이 machine에서 이 repository가 이 plugin version들에
수렴했다"는 사실이고 version-up이 session 시작에 읽는다(update-convergence). init은 수렴을 *만들고* 기록한다.
무인 machine에는 만들 것이 없다 — repository의 몫은 git으로 왔고 machine의 몫은 `update`가 맞춘다 — 그런데
기록할 길이 없었다.

## Goals / Non-Goals

**Goals:** checkout에 쓰지 않고 machine이 기록을 얻는 결정론적인 길. 그 길이 거짓 기록을 만들지 않을 것.

**Non-Goals:** 기록을 repository에 싣는 것(추적되는 기록은 kit release마다 모든 repository에 commit 하나를
요구한다 — 바꿀 것이 없는 release에서도). session 시작의 hook이 스스로 판정하는 것(init이 쓰는 내용은 root
package의 것이고 plugin은 그것을 모른다). 무인 여부의 탐지(신호가 없다).

## Decisions

1. **술어는 "init이 이 repository에서 바꿀 것이 없다"다** — `settings.merged(current) == current`. init이
   repository에 쓰는 것은 그 파일 하나이고, 같은 함수가 판정하므로 두 command가 어긋날 수 없다.
   `settings.local.json`의 override는 init에서도 note일 뿐이라 여기서도 보지 않는다.
2. **기록은 init과 같은 함수가 쓴다**(같은 key — repository의 home —, 같은 내용 — catalog가 발행하는 version).
   machine의 수렴이 failed나 deferred로 끝나면 쓰지 않는다(init과 같은 규칙). 그 규칙이 같으려면 `update`도 제가
   선 repository를 plugin 단계에 넘겨야 한다: 그 repository의 설치본이 건너뛰어졌을 때(다른 session이 version
   folder를 쓰는 중) "다른 repository에서 마칠 일"이 아니라 이 실행의 실패여야 거짓 기록이 생기지 않는다
   (독립 검증이 재현했다). 넘기는 것은 책임의 범위뿐이고 설치는 하지 않는다 — plugin 단계의 `install` 인자.
3. **줄은 사실이 있을 때만.** 기록했으면 `repository ok …`, 채택했는데 다르면 `repository behind …`(init을
   가리킨다 — exit code는 바꾸지 않는다: machine은 수렴했다), 채택하지 않았으면 아무 줄도 없다 — 그 자리에서
   init을 말하는 것은 #175가 걷어낸 채택 권유다.
4. **entry의 보존은 `source`를 덮고 나머지를 남기는 merge다.** entry가 dict가 아니면 버린다.

## Risks / Trade-offs

- `update`가 "repository를 읽지 않는다"는 종전 문구가 "쓰지 않는다"로 좁아진다. → 읽는 것은 settings 한 파일이다.
- 무인 machine은 `update`를 돌려야 기록을 얻는다(kit release마다 한 번이면 된다). → 자동화의 한 줄이고, 돌리지
  않으면 종전과 같다.
