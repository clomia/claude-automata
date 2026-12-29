# 기억 architecture

기억은 repository의 git 추적 text 그 자체다. database도 색인도 없다 — 회상은 grep이고, 그래서 이름이 검색성을 정한다.

```
WORKING MEMORY                CONSOLIDATION             LONG-TERM MEMORY
untracked, dies with          the only gate             git-tracked text
the loop
  anchor, loop memory   -->   tx transaction      -->   openspec/specs     what the product does
  candidates                  CI, verify, squash        openspec/changes   why it changed
                                                        ARCHITECTURE ...   why it is shaped so
                                     ^                  docs/research      what was measured
                                     |                  CLAUDE.md, rules   what holds in every session
                              refine:docs               comments           what binds one place
                              re-grounds, prunes        .claude/skills     what is done again and again
```

## 승격

loop가 남길 가치를 찾으면 candidates에 두고, 있던 자리로 승격하거나 버린다. 새 창고를 만들지 않는다: 자라기만 하는 저장소는 청소할 빚이
된다. 시행착오와 loop의 상태는 버린다 — 망각은 기능이다.

어느 자리인지는 문장마다 "누가 이것을 검증하는가"로 정한다. 그 표와 자유 산문의 쓰기 규칙은
[docs-surface.md](plugins/tx/references/docs-surface.md)가 소유한다 — tx가 배포하고 refine:docs가 사본을 쓰는, 하나의 글이다.

## 불변식

1. **tx가 유일한 문이다.** 추적 기억에 쓰는 모든 것이 transaction을 지난다. 고치고 지우는 것도 같다.
2. **출처 없는 사실은 들어오지 않는다.** 사실은 재는 방법을 함께 싣는다. 사용자의 말은 사실이 아니라 의도다.
3. **spec의 권위에는 방향이 있다.** 구현할 때는 spec이 코드를 묶고, 재접지할 때는 코드가 진실이다.
4. **재접지는 주기다.** 유지되는 기억도 썩는다. 다시 확인할 수 없게 된 주장은 지운다.
5. **승격은 끝을 기다리지 않는다.** loop는 아무 때나 죽을 수 있다.

## OpenSpec

요구사항과 변경의 역사에는 문법과 기계 검증이 있는 편이 낫다. 그 문법과 CLI(MIT, pin)는 빌리고 prompt는 직접 쓴다.

- **문법은 밖에 둔다.** 이 kit은 agent가 유지한다. 기억의 문법까지 agent의 것이면 agent가 제 기억의 형식을 고칠 수 있다. fork도 같은 까닭으로
  하지 않는다.
- **validate가 값어치다.** agent가 반박할 수 없는 판정이고, 닫기와 CI가 그것을 돌린다. 다시 만들 일이 아니다.
- **upstream의 prompt는 설치하지 않는다.** 질문을 관문으로 세우는데, 무인 loop에는 답할 사람이 없다.
- **squash가 지우는 과정은 change의 글만 기억한다.** 그래서 구조를 바꾸는 변경은 동작이 같아도 change를 남긴다. 그 글의 집은 그것을 land한
  commit이다: `git log --stat -- openspec/changes/archive`. 청한 repository에서는 다음 archive가 tree에서 걷는다.
- **접점은 file 형식과 tx skill이 부르는 CLI command뿐이다.** `npx`로 pin을 부르고 설치하지 않는다. 형식은 plain text라 도구가 사라져도
  기억은 남는다.

## 한계

- 산문의 뜻은 기계가 검증하지 못한다. CI는 형식만 본다. 그럴듯하게 틀린 글은 다음 loop의 입력이 된다.
- hook은 이 machine의 git만 본다. 원격에 바로 쓰는 길은 server의 보호가 있는 repository에서만 닫히고, admin token은 그것도 걷을 수 있다.
- 병합 직전의 짧은 경합은 server가 up-to-date를 강제할 때만 닫힌다.
- 재접지의 주기에는 주인이 없다. 사람이나 purpose loop가 돌린다.
