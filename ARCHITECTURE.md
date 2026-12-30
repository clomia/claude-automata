# claude-automata architecture

Claude Code 위에 얹는 자율 agent 환경이다. 사람은 목적을 주고 결과를 보며, repository에 쓰는 것은 agent다.

```
person ── purpose ──> anchor
                        |
        ploop   a session sails toward the anchor for days     working memory, dies with the loop
                        |  promote or discard
        tx      a change becomes whole, or does not land       the one gate into the repository
                        |
        refine  the repository is put back in order            maintenance, through the same gate

        version-up + the claude-automata command               the machine and the repository keep up
        ------------------------------------------------------------------------------------------
        Claude Code                                            whatever it gives is not built again
```

이 문서는 plugin들이 어떻게 하나가 되는지와 모두에게 걸치는 결정을 소유한다. 한 사실은 한 곳에만 있다.

| 정본 | 소유 |
|---|---|
| [MEMORY.md](MEMORY.md) | 무엇이 기억이고 어떻게 들어가는가 |
| [plugins/ploop/ARCHITECTURE.md](plugins/ploop/ARCHITECTURE.md) | loop |
| [plugins/tx/README.md](plugins/tx/README.md) | transaction |
| [design.md](plugins/principles/design.md) · [judgment.md](plugins/principles/judgment.md) | 판단의 원칙 |
| [plugins/refine/skills/docs/principles.md](plugins/refine/skills/docs/principles.md) | 문서를 정제하는 원칙 |
| [INSTALL.md](INSTALL.md) | 설치된 상태 |
| `openspec/specs/` | 무엇을 하는가 |

## plugin 사이의 계약

- **서로를 모른다.** plugin은 다른 plugin을 부르거나 그 상태를 읽지 않는다. 하나만 설치해도 죽은 말이 남지 않는다.
- **같은 Stop을 둘이 듣는다.** tx의 sync nudge는 hook이 이어 준 정지에서 비켜서므로 ploop이 되민 일 가운데로 rebase가 끼어들지 않는다.
- **청소도 gate를 지난다.** refine의 결과도 tx로 land한다.
- **refine:code는 설계 원칙의 사본으로 판단한다.** `tests/test_principles.py`가 묶는다.
- **loop는 repository를 더럽히지 않는다.** ploop의 상태는 밖에 있고, 들어가는 길은 승격뿐이다.
- **자율 run은 사람을 기다리지 않는다.** ploop과 refine은 `bypassPermissions`에서만 시작하고, 남은 dialog를 거절로 답한다. 두 guard의
  답은 글자까지 같고 `tests/test_unattended_contract.py`가 묶는다. 상태를 나누지 않으려고 사본을 둔다.
- **install cache에는 쓰지 않는다.** machine의 모든 project가 함께 쓰고 update마다 새로 생긴다. runner는 제 root를 `$0`에서 찾아 source를
  바로 실행한다. 강제는 `tests/test_plugin_runtime.py`.

## 언어

산문은 한국어, 식별자와 역할의 이름은 영어, 그림은 영어다. 소유자가 읽는 정본은 한국어이고, 기계가 내는 말(hook의 message, metadata)과
사용자가 처음 만나는 글(tx README, INSTALL)과 판단의 글(judgment.md)은 영어다. 소유자가 제 말로 준 원칙은
어디서나 그 말 그대로 둔다.

## 결정

- **배포는 나가기 전에 동작한다.** land가 곧 배포다. 그래서 병합 전에 진짜 Claude Code session이 그 배포를 update로 받아 loop를 arm하고
  끝까지 돈다(`tests/live_session.py`). 전부터 있던 설정만으로 돌아야 한다: 받은 것만으로 멈추는 배포는 배포가 아니다.
- **Claude Code의 최신만 상대한다.** 사용자의 Claude Code는 스스로 update된다. plugin은 version을 가르지 않고, `engines`가 검증한
  하한을 말하면 harness가 나머지를 막는다.
- **자동 update를 켜지 않는다.** 항해 중인 loop의 plugin이 운영자 모르게 바뀐다. 뒤처졌음은 version-up이 session에 실제로 실린 install을 보고
  말하고, 사람의 한마디로 agent가 따라잡는다. (`docs/research/install-that-loads-2026.md`)
- **따라잡음은 한 덩어리다.** plugin만 올리면 도구와 settings와 seed가 뒤에 남는다. 결정론적인 것은 command가, 판단이 드는 것은 INSTALL.md를
  읽은 agent가 한다. 무엇이 수렴했는지는 machine에 적고 checkout의 settings에 댄다: 수렴한 repository의 새 clone은 조용하다.
- **init은 이 kit이 권하는 환경을 쓴다.** host가 더한 다른 key는 건드리지 않는다. permission mode는 쓰지 않고 걷는다: repository의
  settings에 적힌 `bypassPermissions`는 무시되면서 사용자의 mode까지 가린다.
- **checkout은 없는 plugin을 스스로 채운다.** repository의 settings는 plugin을 켤 뿐 설치하지 않으므로 commit된 `SessionStart` hook 하나가
  맡는다. 있는 것은 옮기지 않는다. (`docs/research/project-plugins-first-session-2026.md`)
- **원칙의 글은 청한 곳에만 간다.** `principles`는 session과 고용된 agent 모두에게 닿는 유일한 길인 hook으로 나르고, marketplace가 꺼 둔
  채로 싣는다. output style은 main에만 닿고, rule은 repository마다 사본이 된다.
- **끝난 이름은 marketplace가 말한다.** `renames`의 `null`이 catalog를 받은 machine마다 그 key를 걷는다.
- **behavior를 바꾸는 정제 workflow는 없다.** 결함을 찾아 고치는 workflow는 발견을 늘리는 쪽으로 발산했다. 정제는 표현만 만지고, 경계를
  고치는 일은 mission이 한다.
- **refine의 agent는 넷씩 나란히 돈다.** 폭은 쓰는 양이 아니라 쓰는 때를 바꾸고, 고치는 단계는 어차피 하나씩이다. script는 skill이 띄운다:
  준비가 결정론적 코드인데 workflow는 file에 닿지 못한다. (`docs/research/claude-usage-limits-2026.md`)
- **닫힌 transaction은 land하거나 park한다.** 이어진 것들은 GitHub stack으로 한 번에 land해 무거운 CI를 한 번만 돌린다. 가벼운 변경의
  생략은 path가 아니라 판단이다. (`docs/research/github-stacked-pr-2026.md`)
- **기존 behavior를 spec으로 옮겨 적지 않는다.** spec은 변경의 delta에서만 태어난다. 소급해 적은 것은 결정의 출처를 지어낸다.
- **ADR, 사실 DB, 문서 index를 두지 않는다.** 결정은 정본에, 측정은 조사 기록에 있다.
