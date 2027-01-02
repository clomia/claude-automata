# ploop — architecture

ploop은 한 session이 anchor를 향해 며칠이고 스스로 항해하게 하는 loop다. Claude Code의 Stop hook이 일을 남긴 정지마다 session을 되밀고,
기다림만 남으면 쉬게 한다. loop를 launch한 session은 끝까지 무인이다.

이 문서는 왜 이 모양인지와 무엇을 왜 버렸는지를 소유한다. 무엇을 하는지는 `openspec/specs/ploop-*`가, 외부 세계의
측정은 `docs/research/`가 소유한다. 코드와 기록은 결정을 번호로 가리킨다 — 번호는 다시 쓰지 않는다.

## Glossary

- **main** — loop를 도는 session agent(depth 0). anchor를 소유하고 작업을 위임하는 orchestrator다.
- **anchor** — main을 붙들어 매는 글. `{session}_anchor.md`에 산다. ploop이 읽는 frontmatter는 `memory:`와 `inbox:` 둘이고, 나머지는 anchor의 말이다.
- **hold** — 정지를 되미는 글: 지금 시각, anchor를 다시 읽고 상태를 대라는 요구, 남은 것이 무엇인가에 따른 갈래, 기억의 자리.
- **쉼(rest)** — loop가 armed인 채, 깨울 것이 turn을 열 때까지 request 없이 있는 것.
- **memory** — loop가 compaction 너머로 들고 가는 것의 자리.
- **inbox** — anchor가 이름 지은 directory. 거기 놓인 file 하나가 도착 하나다.
- **candidates** — repo로 승격하기를 기다리는 사실과 용어의 대기열.

## 핵심 loop

```
main works ── stops
   |  not armed                                    -> passes
   |  something is due in the inbox                -> it is handed over
   |  background work awaited                      -> passes (its end wakes the loop)
   |  something alive will wake it, and it worked
   |  or answered since the last hold              -> rests (asked after 4 min of silence)
   |  otherwise                                    -> hold
   v
main: re-read the anchor · keep working | set up what will wake it | end the loop
```

define(anchor를 쓰는 대화)·loop·docent(기록에 묻는 자리)는 서로 다른 session에서 돌고 loop의 상태는 loop만 쓴다.
사용자의 질의가 loop session에 들어가면 지휘와 문답이 섞이고, 지난 일의 답은 main이 아니라 기록에 있다.

## 상태

전부 repo 밖, `CLAUDE_PLUGIN_DATA`에 `{session}_` 이름으로 산다. hook과 main이 부르는 `bin/ploop-hook`만 쓴다 — 예외는 적는다.

| 파일 | 뜻 |
|---|---|
| `anchor.md` | anchor. 있으면 그 session은 무인이다 — 아무도 지우지 않는다 |
| `active` | armed. launch와 `/ploop:on`이 찍고 off와 끝이 지운다. 밖에서 읽어도 되는 약속이다 |
| `project` | launch directory. docent가 목록을 가르고 `memory:`의 상대 경로가 여기서 시작한다 |
| `loop.log` | launch한 anchor, 개정, 사람을 기다린 멈춤 |
| `memory/` | main과 worker가 쓴다. 안의 `candidates.md`는 비어있는지만 읽는다 |
| `tool_batch` · `asked` · `turn` | main의 마지막 tool batch, 물은 뒤 아무 일도 없었음, 마지막 정지나 API의 실패 뒤로 request가 나갔음(gauge) |
| `woken` | 도는 turn이 없을 때 깨움을 보냈음. gauge가 거두며 turn이 열리는지 본다 |
| `full` · `compact` | context가 70%를 넘었을 때의 수치(gauge), main이 부른 compaction |
| `compacting_{agent}` · `briefed_{agent}` | compaction이 가까움(gauge·PreCompact), 이번 cycle의 지시를 받음 |
| `amend_token` · `amended` | 열린 rebalance, 개정된 anchor |
| `heartbeat_nonce` | 마지막 turn 끝의 timer. 값이 바뀌면 앞선 timer가 물러난다. `.now`는 inbox를 볼 때의 지금이다 |

## Hooks

| Event | 하는 일 |
|---|---|
| UserPromptExpansion | launch·on·off·prepare-compact·rebalance가 하는 일. 할 수 없으면 확장을 막아 본문이 거짓을 말하지 않게 한다 |
| Stop | 핵심 loop의 판정. 나란히, timer를 남긴다(`asyncRewake`) |
| StopFailure | API가 실패한 turn의 timer |
| SessionStart `compact` | 재정박. 나란히, 이름 지은 기억의 본문 — launch에서도 같다 |
| SessionStart `resume` | 죽은 turn이 쥐고 있던 도착을 되돌린다. inbox가 있으면 나란히, timer를 남긴다 |
| PreCompact | 요약에게 기억의 자리를 알린다. 막지 않는다 |
| PostToolBatch | 일했음을 찍고, compaction이 가까운 agent에게 정비를 지시한다 |
| PreToolUse `EnterPlanMode` · PermissionRequest · Elicitation · Notification | 무인 guard |
| gauge (hooks module) | 엔진만 아는 것에 표시를 남기고 거두며, main이 부른 compaction을 실행하고, 붙들린 깨움의 turn을 연다 |

command hook은 모두 `bin/ploop-hook`을 지난다. uv가 없으면 사람이 친 command만 막고 나머지는 조용히 비켜선다.

## 결정

### loop

1. **main은 session agent다.** 지휘는 원래 main의 context에서 일어난다. 별도 operator subagent는 격리의 이득 없이 부채였다.
33. **main이 스스로 판정한다.** 0.82까지는 독립 agent(advisor)가 완수를 인증해야 loop가 끝났고, 그 독자를 위해 다른 agent(narrator)가
    라운드마다 기록을 남겼다. 지금의 model은 anchor를 다시 읽고 상태를 대는 것으로 충분하고, 감사는 정지마다 agent 둘의 값을 치렀다. 감사자가 없으니 누가 끝내는가(`end:`)와 쉬어도 되는가(`rest:`)를 고르는 말도 함께 없앴다: loop는 한 종류다.
34. **끝은 main이 명령으로 낸다.** 정지는 끝이 아니다 — 일을 남긴 침묵과 다 이룬 침묵을 기계는 가르지 못한다. 그래서 끝내는 명령을 따로
    두고, 깨울 것이 없는 hold에만 싣는다: 깨울 것이 있는 loop는 쉬면 되고, 늘 광고하는 출구는 일찍 나가게 한다. 끝난 loop도 `/ploop:on`이
    되살린다.
20. **hold는 시각을 말한다.** main에게는 시계가 없다. 마감은 anchor의 말이고, 시각을 아는 main이 거기에 댄다. 기계가 시각에 끊는 길은 마무리해야
    할 바로 그 시간을 자른다.
3. **`claude -p`를 쓰지 않는다.** hook에서 임시 session을 띄우는 것은 구독 약관상 계정을 잃을 수 있는 자동화다.
15. **prompt는 신호가 아니다.** 사람의 말, background의 알림, ESC 어느 것도 loop를 멈추지 않는다 — 멈춘다면
    loop는 스스로 권한 위임의 완료 알림에 죽는다. 멈추는 것은 `/ploop:off`다.
16. **hold는 background까지 빈 정지에만 간다.** 판정은 위임한 일을 거둔 뒤라야 유효하다. 완료가 session을 깨운다고 명세가
    약속하는 것(subagent, workflow, MCP task, 도는 shell)만 기다린다. 나머지는 기다리지 않는다: 이른 hold가 멈춘 loop보다 낫다.
18. **arm하는 문이 환경을 검사한다.** nested subagent depth, auto-compact, `bypassPermissions`. harness의 기본값이 release마다
    움직여 조용히 다른 loop가 된다. 쓰는 것은 init이고 ploop은 읽는다. 드러나는 값은 실제로 적용된 것을 본다 — 적혀 있으나
    듣지 않는 설정이 가장 찾기 어렵다. 없어도 loop가 서는 것은 요구하지 않는다.
25. **무인 guard: 기다림을 없앨 뿐 승인하지 않는다.** 권한 요청과 질문은 이유와 함께 거절하고, plan mode는 들어가기 전에 막는다
    (나오는 데 승인이 필요하다). 판정의 단위는 session이다: off 뒤의 turn도 사람 없이 돈다. harness의
    `permissions.denyInsteadOfPrompting`은 같은 일을 하지만 user·managed 설정에서만 듣는다.
    (`docs/research/unattended-dialogs-2026.md`)

### 쉼과 잠

30. **깨울 것이 있으면 쉰다.** 정지 입력의 도는 monitor와 예약된 wakeup, 그리고 inbox가 깨울 것이다. 그 끝도 turn을 열므로 자는
    동안 지켜볼 것이 없다. 없으면 정지마다 붙든다. **tool 없는 답이 쉼이다.** 일은 물음 하나를 남기고, 물음은 main의 request가 4분 없을 때
    온다: 밖에서 오는 일에서 물음은 미는 힘이 아니라 빠뜨린 것의 확인이고, 잇달아 온 일에 한 번이면 된다. 4분은 5분짜리 prompt cache가 식기
    전에 끝나는 가장 긴 대기다. 누가 turn을 열었는지는 가르지 않는다 — 엔진은 통로를 말해 줄 뿐 대화를 말해 주지 않는다. 도는
    turn에 떨어지지 않도록 gauge가 request마다 표시를 남기고 정지가 거둔다; `turn.start`는 다른 hook이 막은 정지를 놓친다. API가 실패한
    turn에는 정지가 없어 gauge가 거둔다: StopFailure의 hook은 다음 turn의 첫 request보다 늦게 끝날 수 있다. launch나
    재개 뒤 아무 일도 없었으면 곧바로 묻는다: 그것은 일을 시킨 것이다. (`docs/research/session-wake-sources-2026.md`,
    `docs/research/turn-under-way-2026.md`, `docs/research/failed-turn-end-2027.md`)
31. **쉬는 자리의 compaction은 main이 부른다.** window가 일으키는 compaction은 일의 한가운데에 온다. 잃을 것이 없는 자리는
    조용함으로 알 수 없어, 70%를 넘었을 때 이미 가는 물음에 한 줄로 묻는다. 묻는 것은 "열린 일이 있는가"가 아니라 "다시 이어받을 수
    있는가"다: 남의 답을 기다리는 일도 열린 일이다. 너무 이른 것이 더 나쁜 실수이므로 부름은 마지막 행위일 때만 선다 — 뒤따른
    tool, 남은 background, 다음 turn이 거둔다. 실행은 gauge가 한다. command hook에는 길이 없다. (`docs/research/compaction-at-rest-2026.md`)
19. **heartbeat — 침묵 3시간이 loop를 깨운다.** 끝날 수 없는 background를 기다리면 어떤 hook도 돌지 않는다. 왜 자는지 가리지
    않고 길이만 묶는다: 명령의 문자열로 가려 보려던 시도는 끝없는 목록이 됐다. 정지마다, 그리고 API가 실패한 turn 끝에 timer
    하나를 남기고 새 것이 앞선 것을 물린다. 자는 것은 sh다 — uv는 python 위에 남아 무겁다. 쉴 수 있는 정지가 남기는 것은 물음과 inbox의
    timer뿐이다. session cron은 30일에 사라지고 monitor는 없는 host가 있다. **보낸 깨움은 turn을 연다.** 한도가 서 있다고 믿는 동안 Claude Code는
    깨움을 대화에 적기만 하고, turn이 없으면 그 끝이 남길 timer도 없어 loop가 귀를 닫는다. 한도가 일찍 풀린 것은 물어야 안다. 그래서 3초 안에
    request가 없으면 gauge가 제 이름의 prompt로 한 번 연다: 깨움 하나에 request는 많아야 하나다. agent의 알림처럼 ploop이 보내지 않은 것은
    붙들린 채 둔다. (`docs/research/asyncrewake-stop-hook-2026.md`, `docs/research/held-wake-2027.md`)

### 도착

32. **inbox — file 하나가 도착 하나다.** loop에 닿는 길은 여럿이고 저마다 잃는 때가 있다: monitor는 session과 함께 죽고, session cron은
    놓친 시각을 다시 울리지 않고 30일에 끝나며, 다른 session의 message는 살아 있는 session에만 간다. directory는 그 셋을 하나로
    만든다 — 놓는 쪽은 무엇이든 되고, 받을 쪽이 없는 동안 file은 그 자리에 있다. **시각은 수정 시각이다**: 앞날이면 그때 도착한다.
    되풀이는 cron이 file을 놓는 것이고 ploop은 예약을 갖지 않는다. 형식이 없으므로 가르칠 것도 없다. 점으로 시작하는 이름은 쓰는
    중이다. **받은 turn이 끝나야 사라진다.** 그 전에는 이름 앞에 `.taken-`을 달고 있고, launch와 `/ploop:on`과 돌아온 session이 되돌린다. 일하는 loop는 tool
    사이나 정지에서 받고, 쉬는 loop는 timer를 지키던 sh가 5초마다 보다가 깨운다 — 그래서 inbox가 있는 loop는 다른 깨울 것 없이도
    쉰다. session이 죽으면 sh도 물러난다: 남아서 집으면 받을 사람이 없다. 남이 쓰는 자리라 본문은 매번 새로 지은 표시 사이에 놓는다.
    기각: 채널마다의 연결 — 놓는 program의 것이다; anchor 없이 듣기 — 청하지 않은 loop를 깨운다.

### compaction

6. **anchor는 세 겹으로 남는다.** 디스크의 원문, compaction마다 다시 붙는 launch 본문(5,000 token에 잘린다), 재정박이 요약 뒤에
   놓는 전문. "흐려지면 읽어라"는 두지 않는다: 흐려진 쪽은 모른다. 재정박은 notice와 주소를 앞에 싣는다 — harness는
   10,000자를 넘는 배달을 앞 2,000자로 줄인다.
21. **주소는 기계가 배달한다.** launch 본문이 대기열을 채우라고 하므로 주소도 그 turn에 간다. 늦으면 main이 제 경로를 만들고
    기계는 빈 파일을 정상으로 읽는다.
27. **memory의 자리는 하나다.** ploop은 session마다 directory를 준다: temp는 재부팅에, repo 안은 `git clean`에 사라진다. 형태는
    main이 정하고 기계는 고치지도 지우지도 않는다. session보다 오래 살 loop는 anchor의 `memory:`가 자리를 이름 짓고, 그것이
    file이면 launch와 compaction 뒤에 본문을 놓는다 — 잊은 쪽은 무엇을 잊었는지 모른다. 그 본문은 다른 hook이 나른다: 한도는
    hook마다 따로여서 anchor와 자리를 다투지 않는다. 이름 지은 곳은 main만의 것이고 subagent는 ploop의 directory를 듣는다.
28. **compaction을 막지 않고 앞에서 알린다.** 막힌 compaction은 session을 잃을 수 있고 hook은 그 경우를 알아볼 수 없다. 그래서
    6만 token 앞에서 한 번, 일의 자리를 치우고 기억을 고치라고 말한다 — 무엇이 아직 쓰이는지는 이 context만 안다. 지점은 gauge가
    엔진에게서 읽고, 읽지 못하면 요약이 시작됐다는 예고가 대신한다. 요약에게도 부탁한다.
    지시는 skill 본문이 아니라 hook의 context로 간다: 본문은 compaction마다 되살아난다. (`docs/research/compaction-gate-2026.md`)
29. **anchor는 사람이 연 rebalance에서만 바뀐다.** anchor는 사용자의 의도다. typed command만이 권한을 열고 그 turn이 끝나면
    닫힌다. brief는 방법이 아니라 물음 하나를 준다: 지금 아는 것을 다 아는 사용자가 오늘
    launch한다면 무엇을 청하겠는가.

### 표면

12. **`settings.json`을 쓰지 않는다.** 활성화는 launch이고, anchor 없이는 아무것도 돌지 않는다.
17. **docent는 hook도 쓰기도 없다.** 기록을 물을 때 해석한다. 목록은 launch directory로 가른다 — loop는 transcript의 보존기간보다
    오래 살 수 있어 transcript로는 가를 수 없다.

## 기대는 것과 한계

- **gauge는 early access 위에 있다.** 멎으면 정비 지시가 늦고, 물음이 도는 turn에 떨어질 수 있고, 한도에 붙들린 깨움이 그대로 남고, 쉬는 자리의 compaction은
  권해지지 않는다. loop의 정지와 재정박은 닿지 않는다. 그 밖의 자리에는 들이지 않는다. plugin 하나에 module은 하나다.
- **연속으로 막은 정지에는 harness의 상한이 있다**(기본 8). tool을 쓰면 다시 센다. 그것이 침묵의 상한이다.
- **일찍 이룬 줄 아는 main을 아무도 붙들지 않는다.** hold가 한 번 더 묻고, 그 뒤는 anchor가 얼마나 분명한가에 달렸다.
- **쉬는 loop는 말로만 답한 일을 붙들지 않고**, 일을 남기고 멈춘 것은 4분 늦게 붙든다.
- **24시간 넘게 남은 한도는 메뉴로 끝나고, 그 뒤에서는 wake가 배달되지 않는다.** `CLAUDE_CODE_RETRY_WATCHDOG`이 harness의 답이고 켜는
  것은 운영자다: 기다리는 turn은 끝나지 않아 밖에서 보이지 않고, 시작할 때의 login에 묶인다.
- **무인 session에 돌아온 사람도 guard를 받는다.** 사람의 일은 새 session에서 한다.
- **지난 session의 기록은 줄어들지 않는다.**
