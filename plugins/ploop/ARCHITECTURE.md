# ploop — architecture

ploop은 한 session이 anchor를 향해 며칠이고 스스로 항해하게 하는 loop다. Claude Code의 Stop hook이 정지마다
session을 되밀고, 독립 advisor가 완수를 인증할 때 끝난다. loop를 launch한 session은 끝까지 무인이다.

이 문서는 왜 이 모양인지와 무엇을 왜 버렸는지를 소유한다. 무엇을 하는지는 `openspec/specs/ploop-*`가, 외부 세계의
측정은 `docs/research/`가 소유한다. 코드와 기록은 결정을 번호로 가리킨다 — 번호는 다시 쓰지 않는다.

## Glossary

- **main** — loop를 도는 session agent(depth 0). anchor를 소유하고 작업을 위임하는 orchestrator다.
- **anchor** — main을 붙들어 매는 글. `{session}_anchor.md`에 산다. frontmatter가 `deadline:`·`end:`·`rest:`·`memory:`·`inbox:`를
  싣는다.
- **round** — directive와 directive 사이.
- **directive** — advisor loop가 매 정지에 받는 상비 지침: narrator 호출, 자기감사, 조건부 advisor 호출.
- **hold** — `end: own`인 loop가 directive 대신 받는 것: directive에서 narrator와 advisor를 걷어낸 나머지.
- **쉼(rest)** — `rest: own`인 loop가 armed인 채, 깨울 것이 turn을 열 때까지 request 없이 있는 것.
- **memory** — loop가 compaction 너머로 들고 가는 것의 자리.
- **inbox** — anchor가 이름 지은 directory. 거기 놓인 file 하나가 도착 하나다.
- **candidates** — repo로 승격하기를 기다리는 사실과 용어의 대기열.
- **loop.log** — flight recorder. round의 서사, 감사 보고, 사람을 기다린 멈춤이 시간순으로 쌓인다.
- **bare 정지** — directive를 받고 tool을 한 번도 쓰지 않은 정지.

## 핵심 loop

```
main works ── stops
   |  not armed                                    -> passes
   |  something is due in the inbox                -> it is handed over
   |  background work awaited                      -> passes
   |  `end: own`
   |     may rest, and worked or answered already  -> passes (asked after 4 min of silence)
   |     otherwise                                 -> hold
   |  advisor still in flight                      -> passes (its end wakes the loop)
   |  narration of the round before                -> loop.log
   |  report, written by an advisor that ran
   |     ending token                              -> log it, END
   |     findings                                  -> log it, audit history
   |  advisor ran, wrote nothing | bare stop       -> anomaly; the second in a row ENDS
   |  cut this round out of the transcript         -> directive
   v
main: narrate the round · re-read the anchor · keep working, or convene the advisor
```

| 참여자 | 도구 | model | 하는 일 |
|---|---|---|---|
| **main** | 전체 | session의 것 | anchor를 지휘한다 |
| **narrator** | `Read` `Write` | `sonnet[1m]` | 끝난 round의 transcript 조각을 서사로 줄인다 |
| **advisor** | 읽기 + `Write` | `opus[1m]` | anchor에 상태를 대고 보고나 종결 token을 쓴다 |

define(anchor를 쓰는 대화)·loop·docent(기록에 묻는 자리)는 서로 다른 session에서 돌고 loop의 상태는 loop만 쓴다.
사용자의 질의가 loop session에 들어가면 지휘와 문답이 섞이고, 지난 round의 답은 main이 아니라 기록에 있다.

## 상태

전부 repo 밖, `CLAUDE_PLUGIN_DATA`에 `{session}_` 이름으로 산다. hook과 main이 부르는 `bin/ploop-hook`만 쓴다 — 예외는 적는다.

| 파일 | 뜻 |
|---|---|
| `anchor.md` | anchor. 있으면 그 session은 무인이다 — 아무도 지우지 않는다 |
| `active` | armed. launch와 `/ploop:on`이 찍고 off와 종료가 지운다 |
| `project` | launch directory. docent가 목록을 가르고 `memory:`의 상대 경로가 여기서 시작한다 |
| `loop.json` | ledger: 감사 기록, round 번호와 시작 줄, 연속 이상, phase |
| `loop.log` · `advice_history.md` · `round.jsonl` | 기록, advisor가 읽는 지난 감사, narrator가 읽는 이번 round |
| `memory/` | main과 worker가 쓴다. 안의 `candidates.md`는 비어있는지만 읽는다 |
| `advisor_token` · `advisor_running` · `advisor_stopped` | round당 감사 하나의 허가, 도는 중, 끝난 것을 봤음 |
| `tool_batch` · `asked` · `turn` | main의 마지막 tool batch, 물은 뒤 아무 일도 없었음, 마지막 정지 뒤로 request가 나갔음(gauge) |
| `full` · `compact` | context가 70%를 넘었을 때의 수치(gauge), main이 부른 compaction |
| `compacting_{agent}` · `briefed_{agent}` | compaction이 가까움(gauge·PreCompact), 이번 cycle의 지시를 받음 |
| `amend_token` · `amended` | 열린 rebalance, 개정된 anchor |
| `heartbeat_nonce` | 마지막 turn 끝의 timer. 값이 바뀌면 앞선 timer가 물러난다. `.now`는 inbox를 볼 때의 지금이다 |
| `advice.md` · `narration.md` | advisor와 narrator가 쓴다. system temp에 있다 — 보호된 `~/.claude` 아래의 `Write`는 막힐 수 있다 |

## Hooks

| Event | 하는 일 |
|---|---|
| UserPromptExpansion | launch·on·off·prepare-compact·rebalance가 하는 일. 할 수 없으면 확장을 막아 본문이 거짓을 말하지 않게 한다 |
| Stop | 핵심 loop의 판정. 나란히, timer를 남긴다(`asyncRewake`) |
| StopFailure | API가 실패한 turn의 timer |
| SessionStart `compact` | 재정박. 나란히, 이름 지은 기억의 본문 |
| SessionStart `resume` | 죽은 turn이 쥐고 있던 도착을 되돌린다. inbox가 있으면 나란히, timer를 남긴다 |
| PreCompact | 요약에게 기억의 자리를 알린다. 막지 않는다 |
| PostToolBatch | 일했음을 찍고, compaction이 가까운 agent에게 정비를 지시한다 |
| PreToolUse `Agent` · SubagentStop | advisor의 허가와 끝 |
| PreToolUse `EnterPlanMode` · PermissionRequest · Elicitation · Notification | 무인 guard |
| gauge (hooks module) | 엔진만 아는 것에 표시를 남기고, main이 부른 compaction을 실행한다 |

command hook은 모두 `bin/ploop-hook`을 지난다. uv가 없으면 사람이 친 command만 막고 나머지는 조용히 비켜선다.

## 결정

### loop

1. **main은 session agent다.** 지휘는 원래 main의 context에서 일어난다. 별도 operator subagent는 격리의 이득 없이 부채였다.
2. **hook은 지시하고 main이 실행한다.** hook은 tool을 부를 수 없다. 두 Agent 호출은 hook이 글자 그대로 써서 넘긴다 —
   LLM이 구성할 것이 없다.
3. **`claude -p`를 쓰지 않는다.** hook에서 임시 session을 띄우는 것은 구독 약관상 계정을 잃을 수 있는 자동화다. subagent는
   모든 요금제의 정식 기능이다.
4. **기록은 round마다 narrator가 남긴다.** hook은 transcript를 parsing하지 않고 줄로만 자른다: 형식이 바뀌어도 틀리는
   방향이 "넓게"다. directive마다 자르므로 조각은 언제나 한 round이고, 사용자의 말과 main의 반박이 다음 감사에 닿는다.
5. **숫자 상한이 없다.** 수렴은 anchor에 대한 판정이고, 상한은 deadline과 `/ploop:off`가 맡는다.
9. **감사는 round당 하나, 보고는 출처가 있어야 판정이다.** 보고의 경로가 directive에 드러나 있으므로, 허가를 쓴 advisor나 끝난
   것이 관측된 advisor의 것만 읽는다. 두 출처는 서로 독립이라 hook 하나가 표류해도 정당한 판정이 위조로 읽히지 않는다.
   종결 token은 단독 줄일 때만 신호다 — advisor의 지침이 그 문자열을 가르치므로 산문에 나올 수 있다.
10. **두 agent는 background에서 돌고, 순서는 gate가 잡는다.** 대화형 session은 subagent를 기다릴 수 없다. 그 뒤의 정지는
    background gate가 붙들고 완료가 main을 깨운다. 도는 advisor 위에 다시 지시하면 advisor가 증식하므로 그동안 정지는 지나간다.
14. **이상은 한 번 바로잡고, 잇달아 두 번이면 끝낸다.** advisor가 빈손으로 끝났거나 main이 침묵했거나 같은 셈이다. 두 번의 침묵은
    main의 비상구이고 완수로 위장하지 않는다. 그 출구는 첫 침묵 뒤에만 알린다: 늘 광고하면 과신한 main이 감사를 우회한다.
15. **prompt는 신호가 아니다.** 사람의 말, background의 알림, ESC 어느 것도 loop를 멈추지 않는다 — 멈춘다면
    loop는 스스로 권한 위임의 완료 알림에 죽는다. 멈추는 것은 `/ploop:off`다.
16. **지침은 background까지 빈 정지에만 간다.** 판정은 위임한 일을 거둔 뒤라야 유효하다. 완료가 session을 깨운다고 명세가
    약속하는 것(subagent, workflow, MCP task, 도는 shell)만 기다린다. 나머지는 지나친다: 이른 지침이 멈춘 loop보다 낫다.
18. **arm하는 문이 환경을 검사한다.** nested subagent depth, auto-compact, `bypassPermissions`. harness의 기본값이 release마다
    움직여 조용히 다른 loop가 된다. 쓰는 것은 init이고 ploop은 읽는다. 드러나는 값은 실제로 적용된 것을 본다 — 적혀 있으나
    듣지 않는 설정이 가장 찾기 어렵다. 없어도 loop가 서는 것은 요구하지 않는다.
20. **deadline은 정보이고 집행은 advisor다.** 만료는 "계속 작업"의 갈래를 닫고 소집을 지시로 만든다. 기계가 시각에 끊는 길은
    마무리해야 할 바로 그 시간을 자른다.
22. **advisor는 완수의 gate다.** 매 round 감사하던 형태는 지난 round의 흠만 찾으며 복잡도를 키웠다. 지금은 anchor의 좌표를
    인용한 판정만 하고, main은 보고를 지시가 아닌 관찰로 읽는다. main의 자기인증은 버렸다: 확신이 클수록 감사를 건너뛰는
    역선택이다. `/goal`은 대화만 읽고 상태를 재지 못한다. Stop의 agent hook은 정지마다 판정하는, 버린 형태다.
24. **bare 정지는 tool의 부재로 안다.** directive의 첫 걸음이 tool 호출이다. 표시가 한 번도 찍히지 않았으면 판정하지 않는다 —
    건강한 loop를 끝내는 것이 더 나쁘다.
25. **무인 guard: 기다림을 없앨 뿐 승인하지 않는다.** 권한 요청과 질문은 이유와 함께 거절하고, plan mode는 들어가기 전에 막는다
    (나오는 데 승인이 필요하다). 판정의 단위는 session이다: off 뒤의 turn도 사람 없이 돈다. harness의
    `permissions.denyInsteadOfPrompting`은 같은 일을 하지만 user·managed 설정에서만 듣는다.
    (`docs/research/unattended-dialogs-2026.md`)

### 끝이 없는 loop

26. **`end: own` — 붙들되 감사하지 않는다.** 끝이 anchor의 것이면 인증할 것이 없고, 그러면 advisor와 그 독자를 위한 기록도 없다.
    hold는 끝을 말하지 않는다 — 어떤 정지도 끝이 아니다. 읽지 못하는 선언은
    launch를 막는다: 며칠 동안 다른 loop를 돌게 된다. loop의 종류는 launch가 말하고 재정박이 되말한다.
30. **`rest: own` — 깨울 것이 있으면 쉰다.** 정지 입력의 도는 monitor와 예약된 wakeup이 깨울 것이다. 그 끝도 turn을 열므로 자는
    동안 지켜볼 것이 없다. 없으면 `end: own`처럼 붙든다. 전역 행동이 아니라 선언인 이유: 그 monitor는 다른 plugin이 다른 까닭으로
    띄웠을 수 있다. **tool 없는 답이 쉼이다.** 일은 물음 하나를 남기고, 물음은 main의 request가 4분 없을 때 온다: 이 loop의 일은
    밖에서 오므로 물음은 미는 힘이 아니라 빠뜨린 것의 확인이고, 잇달아 온 일에 한 번이면 된다. 4분은 5분짜리 prompt cache가 식기
    전에 끝나는 가장 긴 대기다. 누가 turn을 열었는지는 가르지 않는다 — 엔진은 통로를 말해 줄 뿐 대화를 말해 주지 않는다. 도는
    turn에 떨어지지 않도록 gauge가 request마다 표시를 남기고 정지가 거둔다; `turn.start`는 다른 hook이 막은 정지를 놓친다. launch나
    재개 뒤 아무 일도 없었으면 곧바로 묻는다: 그것은 일을 시킨 것이다. (`docs/research/session-wake-sources-2026.md`,
    `docs/research/turn-under-way-2026.md`)
31. **쉬는 자리의 compaction은 main이 부른다.** window가 일으키는 compaction은 일의 한가운데에 온다. 잃을 것이 없는 자리는
    조용함으로 알 수 없어, 70%를 넘었을 때 이미 가는 물음에 한 줄로 묻는다. 묻는 것은 "열린 일이 있는가"가 아니라 "다시 이어받을 수
    있는가"다: 남의 답을 기다리는 일도 열린 일이다. 너무 이른 것이 더 나쁜 실수이므로 부름은 마지막 행위일 때만 선다 — 뒤따른
    tool, 남은 background, 다음 turn이 거둔다. 실행은 gauge가 한다. command hook에는 길이 없다. (`docs/research/compaction-at-rest-2026.md`)

### 잠

19. **heartbeat — 침묵 3시간이 loop를 깨운다.** 끝날 수 없는 background를 기다리면 어떤 hook도 돌지 않는다. 왜 자는지 가리지
    않고 길이만 묶는다: 명령의 문자열로 가려 보려던 시도는 끝없는 목록이 됐다. 정지마다, 그리고 API가 실패한 turn 끝에 timer
    하나를 남기고 새 것이 앞선 것을 물린다. 자는 것은 sh다 — uv는 python 위에 남아 무겁다. 쉴 수 있는 정지가 남기는 것은 물음과 inbox의
    timer뿐이다.
    session cron은 30일에 사라지고 monitor는 없는 host가 있다. (`docs/research/asyncrewake-stop-hook-2026.md`)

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
   놓는 전문. "흐려지면 읽어라"는 두지 않는다: 흐려진 쪽은 모른다. 재정박은 종류의 notice와 주소를 앞에 싣는다 — harness는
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
    닫힌다. loop의 종류는 바꾸지 못한다. brief는 방법이 아니라 물음 하나를 준다: 지금 아는 것을 다 아는 사용자가 오늘
    launch한다면 무엇을 청하겠는가.

### 표면

8. **narrator의 지시는 행동만 청한다.** 생각을 나열하라고 하면 model의 safeguard가 첫 요청에서 거부한다
   (`docs/research/narrator-wording-2026-12.md`).
12. **`settings.json`을 쓰지 않는다.** 활성화는 launch이고, anchor 없이는 아무것도 돌지 않는다.
17. **docent는 hook도 쓰기도 없다.** 기록을 물을 때 해석한다. 목록은 launch directory로 가른다 — loop는 transcript의 보존기간보다
    오래 살 수 있어 transcript로는 가를 수 없다.

## 기대는 것과 한계

- **gauge는 early access 위에 있다.** 멎으면 정비 지시가 늦고, 물음이 도는 turn에 떨어질 수 있고, 쉬는 자리의 compaction은
  권해지지 않는다. loop의 정지와 감사와 재정박은 닿지 않는다. 그 밖의 자리에는 들이지 않는다. plugin 하나에 module은 하나다.
- **연속으로 막은 정지에는 harness의 상한이 있다**(기본 8). tool을 쓰면 다시 센다. `end: own`에서는 그것이 침묵의 상한이다.
- **일하기만 하고 소집하지 않는 loop는 기계가 멈추지 못한다.** deadline과 `/ploop:off`가 있다.
- **background가 끝내 비지 않으면 advisor는 소집되지 않는다.**
- **소집 round의 서사는 그 감사에 없다.** 상태의 실측이 먼저이고, 틀리면 한 번 더 묻는다.
- **worker 안의 일은 advisor에게 보이지 않는다.** 산출은 관측이 아니라 gate가 판정한다.
- **`end: own`에는 감사도 기록도 없다.** 쉬는 loop는 말로만 답한 일을 붙들지 않고, 일을 남기고 멈춘 것은 4분 늦게 붙든다.
- **주간 한도의 메뉴가 떠 있으면 wake가 배달되지 않는다.** init이 켜는 `CLAUDE_CODE_RETRY_WATCHDOG`이 그 답이다:
  turn이 끝나지 않고 풀릴 때까지 기다린다. 기다리는 turn은 시작할 때의 login에 묶인다 — 계정을 바꾸는 쪽이 그 turn도 끊는다.
- **무인 session에 돌아온 사람도 guard를 받는다.** 사람의 일은 새 session에서 한다.
- **`loop.log`와 지난 session의 기록은 줄어들지 않는다.**
