# Design — machine-record

## Context

기록의 형태는 두 번 바뀌었다: 시각(#171) → repository의 home에 묶은 version(#175). 둘 다 "이 자리에서 init이
돌았는가"를 물었다. 소비자 둘이 최종 head를 적용하며 그 물음이 틀렸음을 보였다: 팀을 clone으로 편성하는 쪽은
수렴한 repository의 checkout마다 안내를 받았고, worker fleet은 session마다 `update`를 돌려 기록을 만들었다.

## Goals / Non-Goals

**Goals:** 수렴한 repository의 어떤 checkout도, 수렴한 machine에서는 아무것도 돌리지 않고 조용할 것. 수렴하지
않은 checkout(settings가 다른)은 여전히 들을 것. init이 쓰는 내용을 두 곳에 적지 않을 것.

**Non-Goals:** repository마다 "한 번은 듣게" 하는 것 — settings가 이미 init이 쓸 내용인 repository는 듣지 않는다
(repository의 나머지 몫: seed는 다음 `/tx:open`이 맞추고, spec의 형태는 CI가 말한다). 모든 repository가 들어야
하는 release는 init이 쓰는 내용을 하나 움직이면 된다 — 그 지렛대가 이 설계 안에 있다. 추적되는 기록(release마다
모든 repository에 commit을 요구한다), repository의 정체를 origin URL이나 root commit으로 삼는 것(URL의 표기,
shallow clone에서 갈린다).

## Decisions

1. **기록은 `{versions, requires, refuses}` 한 object다.** `requires`는 `[경로, 값]`의 목록, `refuses`는 `[경로,
   값들]`의 목록. 판정: 모든 required 경로가 그 값을 정확히 갖고, refused 값이 서 있지 않다.
2. **`merged`는 `requirements()`를 적용해서 만든다.** 그래서 `merged(s) == s`와 plugin의 `satisfies(s, …)`는
   구성상 같고, root의 test가 CLI가 쓴 실제 파일을 plugin으로 읽어 표본들에서 확인한다. 경로의 끝 값은
   통째로 비교한다(marketplace entry의 `source`는 dict 하나가 값이다 — entry의 다른 key는 경로 밖이라 자유다).
3. **plugin의 `repository()`는 git 최상위만 돌려준다.** home 계산과 그 binding이 사라진다. linked worktree는 제
   root의 settings로 판정된다.
4. **`update`의 줄은 문구까지 그대로 둔다.** 소비자의 spec과 test가 `repository ok converged as it stands —
   recorded`를 인용한다. 그 줄은 기록이 남았고 그 checkout이 init이 쓸 내용을 담았을 때 나온다 — 종전과 같은 때다.
5. **`update`는 기록을 repository 없이도 쓴다.** machine의 provision 단계에서 한 번이면 된다.
6. **형식 이행은 없다.** 새 CLI는 새 형식만 쓰고 새 plugin은 새 형식만 읽는다. init·update는 plugin을 먼저
   올리고 기록하므로 한 실행 뒤의 session은 둘 다 새것이다.

## Risks / Trade-offs

- 수렴했던 machine이 plugin이 올라간 뒤 한 번 더 듣는다(종전 형식 → 기록 없음). → init·update 한 번.
- 채택했고 settings가 이미 맞는 repository는 release의 안내를 따로 받지 않는다. → Non-Goals에 적은 대로다.
