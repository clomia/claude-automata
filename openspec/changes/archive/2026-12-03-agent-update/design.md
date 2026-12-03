# Design — agent-update

## Context

update에 응하는 일에는 두 부분이 있다: 순서가 정해진 것(plugin, 도구, settings)과 판단이 드는 것(init의 note,
기억의 재형성, repository가 정할 것). 앞의 것이 사람의 손과 UI에 걸려 있었다.

## Decisions

1. **결정론적인 것은 전부 init으로.** agent는 로직을 실행하는 도구가 아니다 — init이 순서대로 하고, 그
   출력이 남은 일의 목록이다. agent는 그 목록과 `INSTALL.md`(상태의 정의)로 판단이 드는 부분만 한다.
2. **init이 plugin을 올린다.** 종전 금지의 근거(scope를 못 찾음, 실패에도 exit 0)는 2.1.335에 없다 — 실측:
   `--scope`가 scope를 지정하고, `--json`이 `updateOutcome`·`oldVersion`·`newVersion` 한 줄을 내며, 없는
   plugin은 exit 1이다. 변한 것이 없는 update는 0.33초다. exit 0에는 `skipped`도 있다(다른 session이 그
   version folder를 쓰는 중 — verify가 바이너리에서 찾았다): `updated`만 올린 것으로 친다. 올리지 못한 것이 이
   repository나 user scope의 것이면 이 수렴의 실패이고, 다른 repository의 것이면 그 repository에서 마칠 일로
   적는다 — 다른 곳의 도는 session이 이 repository의 수렴을 막아서는 안 된다.
3. **update는 machine 전체다.** catalog가 machine의 것이다: 한 repository의 init이 그것을 최신화하면 다른
   repository의 옛 설치본이 load에 실패한다(dependency의 이름이 바뀐 release로 실측). 격리된 config에서
   실측: user scope와 두 repository에 옛 설치본을 둔 machine에서 한 번의 실행이 셋을 다 올렸고, 다른
   repository의 settings는 쓰지 않았다(dependency가 user scope에서 충족될 때 — project scope뿐인 machine이면
   그 repository의 settings에 새 dependency의 key가 쓰인다; 그 repository의 `/plugin` update가 했을 일이다).
   settings·seed·기억은 repository마다의 것이므로 각자의 수렴에 남긴다 — 그 session 시작이 알린다.
4. **현행인 것은 부르지 않는다.** 발행된 version은 CLI가 최신화한 catalog에서 읽는다(`marketplace list
   --json`의 `installLocation`). 수렴한 machine의 init은 update를 한 번도 부르지 않는다. catalog가 읽히지
   않으면 아무것도 현행으로 치지 않는다.
5. **순서가 안전이다.** Claude Code가 plugin이 도는 release보다 낮으면 plugin 단계 전체를 쉰다 — catalog만
   최신화되고 설치본은 올릴 수 없는 상태가 가장 나쁘다.
6. **사람의 command는 하나, 이름은 `update`.** 발행본이 새로워졌든 repository가 plugin을 못 따라갔든 같은
   일이 답이다. 그 일이 plugin update를 품게 됐으므로 `converge`보다 `update`가 맞고, 안내를 처음 보는
   사람이 뜻을 안다. `/plugin` UI는 더 필요 없다.
7. **agent에게 말한다.** 사람에게 보이는 한 줄은 읽히지 않을 수 있고 English다. session 시작이 같은 사실을
   agent의 context로 건네면, agent가 사용자의 언어로 한 번 알리고 동의를 받아 전부 한다. 무인 run에는
   동의할 사람이 없다 — 그대로 두고 보고한다. skill은 여전히 사람만 부른다: 명시적인 길이다.
8. **사람의 말 없이는 아무것도 바뀌지 않는다.** session 시작이 init을 돌리지 않는다(도는 환경을 운영자
   모르게 바꾼다 — auto-update 비채택과 같은 이유).
9. **kit이 침묵하는 상태의 입구는 설치의 한 줄이다.** plugin이 load에 실패하면 version-up도 말하지 못한다.
   그때 사람이 아는 길은 "다시 설치"이고, 그 prompt가 읽게 하는 `INSTALL.md`가 그 경우를 적는다 — init이
   고친다.
   - 기각: repository에 항상 load되는 rule 파일을 심는 길 — 드문 사건을 위해 매 session의 context를 쓰고
     host harness에 손을 댄다. plugin 밖 user-level hook — 사용자의 settings를 침범한다.
   - 기각: 옛 이름을 새 이름에 의존하는 빈 plugin으로 남기는 길 — owner 결정: 그것이 legacy다. 올리는 것은
     쓰는 쪽의 일이고, kit의 몫은 그 일이 한마디로 되게 하는 것이다.

## Risks

- init이 다른 repository의 설치본을 올린다. 항목마다 어디의 무엇을 올렸는지 보고한다.
- `lastUpdated`·`installLocation`·`update --json`의 field는 CLI의 표면이다. 어긋나면 update는 "전부
  부른다"로, 안내는 "말하지 않는다"로 degrade한다.
