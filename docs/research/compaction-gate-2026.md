# compaction gate — hook이 자동 compaction을 미뤄도 되는가, 그 앞에서 지시를 전달할 수 있는가

- Date: 2026-12-02 (hooks module 실측을 2026-12-03에 더했다)
- Question: armed loop의 agent가 compaction으로 context를 잃기 전에 memory를 최신화하게 하려면 —
  (1) hook이 자동 compaction을 미룰 수 있는가, 미뤄도 안전한가. (2) compaction을 앞둔 agent(main·subagent)에게
  hook이 지시를 전달할 수 있는가. (3) hook이 auto-compact 지점을 알 수 있는가. (4) 그 지점을 harness에게
  직접 물을 수 있는가, 물어도 안전한가. ploop 결정 28의 전제.
- Method: Claude Code 2.1.334(Haiku 5.5, Claude Ultra). ① 설치된 번들(bun-compiled ELF)의 JS source 영역을
  binary grep + context dump로 정적 분석. ② live canary — 사설 tmux socket의 scratch project(system temp
  아래)에서 `claude --permission-mode bypassPermissions --settings <overlay> --debug-file <log>`로 대화형
  session을 띄웠다. overlay는 `CLAUDE_CODE_AUTO_COMPACT_WINDOW`(100000·200000·400000)로 window를 낮췄고, 기록
  hook 하나를 PreCompact·PostCompact·PostToolBatch·Stop·SessionStart·SubagentStop에 걸었다(event·`trigger`·
  `agent_id`·시각을 JSONL로, PreCompact는 계획된 횟수만큼 exit 2). context는 약 22K token짜리 text file을
  Read시켜 채웠다. ③ timing probe — PostToolBatch·PreCompact hook이 시작 0·30·60·100·150·250·500ms 뒤에
  transcript의 마지막 assistant row를 다시 읽어 기록. ④ 이 machine의 실제 session transcript(2.1.327–2.1.334,
  main·subagent file 130개)에 있는 `compact_boundary` row 33개 전수 집계. ⑤ 구현된 ploop을 `--plugin-dir`로
  실은 session의 live 검증(window 200000, main과 background subagent 하나, 각자 약 22K token씩 읽으며 진행).
  ⑥ 공식 문서(hooks·model-config·settings-reference·monitoring-usage·changelog, 2026-12-02 fetch) 대조.
  ⑦ hooks module 실측(2026-12-03, 2.1.334·2.1.335, Haiku 5.5): `turn.step`·`session.compact`에 기록 hook을 건
  module을 `--plugin-dir`로 실어 main 2회·subagent 2회의 compaction을 관측하고(window 200000), 구현된
  gauge를 실은 ploop loop와 gauge가 없는 call을 하도록 고친 사본을 같은 anchor로 돌려 transcript의 row
  순서를 견줬다. 공식 문서의 mods 장(overview·reference·events·admin·troubleshoot)과 CHANGELOG를 같은 날
  fetch해 대조했고, 엔진이 쓰는 타입 정의(`claude-code.d.ts`)의 머리말을 읽었다.

## 발견

### 막을 수 있는가

- ✅ **막힌 자동 compaction은 다음 model request 직전마다 다시 시도된다.** window 100000 session에서
  PreCompact(auto)를 세 번 exit 2로 막자 직전 tool batch가 끝날 때마다 다시 fire했고(27.0s → 29.2s → 32.6s),
  네 번째를 통과시키자 compaction이 진행됐다. subagent(general-purpose)의 compaction도 같다 — 그 event는
  `agent_id`·`agent_type`을 싣는다.
- ❌ **막는 것은 안전하지 않다.** 번들의 compaction 함수는 PreCompact hook이 막았을 때
  `if(!e.requestCannotGoOut||Yo.blockedByOrganization||!$ld())` 이면 compaction을 건너뛰고, 차단을 넘어
  진행하는 가지의 조건 `$ld()`는 `CLAUDE_CODE_REMOTE && <feature flag, 기본 false>`다 — cloud session
  전용이다. local session에서는 request가 compaction 없이 나갈 수 없는 시도(`requestCannotGoOut`)에서도
  차단이 존중되고, 그 request는 실패한다. 공식 hooks 문서도 같다: "If compaction was triggered to recover
  from a context-limit error already returned by the API, the underlying error surfaces and the current
  request fails." PreCompact의 input에는 두 경우를 가를 field가 없다(`trigger`는 둘 다 `auto`).
- ✅ **threshold와 window 사이의 여유는 약 33K token이다.** 공식 model-config: "On `auto` at 400K,
  compaction runs at about 367K tokens", window를 1M으로 두면 "compaction runs at about 967K tokens".
  window를 model 한계에 맞춘 session에서는 붙든 동안의 tool batch 하나(Read 하나가 25K token까지)가 벽을
  넘긴다.
- ✅ **hook의 exit 2는 hook 자신의 뜻이 아니어도 차단이다.** `uv`는 자체 실패(쓸 수 없는 cache, 맞는
  python 없음)에 exit 2로 끝난다 — runner가 그 code를 그대로 넘기면 PreCompact에서는 차단으로 읽힌다.

### 지점을 알 수 있는가

- ✅ **hook의 input에는 context 크기도 auto-compact 지점도 없다**(공식 common input fields). window는
  `--autocompact`, `CLAUDE_CODE_AUTO_COMPACT_WINDOW`, model별 `modelSettings`, `autoCompactWindow`, 그리고
  Anthropic이 model마다 조정하는 `auto` 순으로 harness가 해석한다(공식 model-config).
- ✅ **context 크기는 transcript에서 읽힌다.** assistant row의 `message.usage` 네 값
  (`input_tokens`·`cache_creation_input_tokens`·`cache_read_input_tokens`·`output_tokens`)의 합이 다음
  request가 출발하는 크기다. boundary 33개에서, 그 직전 마지막 답의 합과 harness가 boundary에 적은
  `preTokens`의 차이는 0–13.2K였다(마지막 tool batch의 결과만큼 낮다; 1M session 11건은 93–2,014).
  subagent의 transcript는 main transcript에서 확장자를 뗀 directory 아래 `subagents/agent-<agent_id>.jsonl`에
  깊이와 무관하게 평평하게 놓인다 — 공식 문서가 SubagentStop의 `agent_transcript_path` 예시로 보이는
  layout이다.
- ✅ **transcript는 대화를 100ms 뒤따른다.** 번들의 transcript write queue는 `FLUSH_INTERVAL_MS=100`이다.
  timing probe에서 hook 29회 중 26회는 시작 시점에 직전 assistant row가 disk에 없었고, 61ms 또는 101ms
  뒤부터 보였다(직전 row가 280ms 넘게 묵은 3회만 곧바로). 그래서 tool batch 직후의 hook이 읽는 마지막
  답은 대개 한 request 전의 것이고, compaction 직후의 첫 batch에서는 compaction이 가져간 답이다
  (disk 169,658 → 새 row 46,427이 101ms 뒤에).
- ✅ **요약은 미리 계산될 수 있고, 그때 PreCompact는 계산을 시작할 때 한 번만 fire한다.** 공식
  monitoring-usage: "Auto-compaction can prepare a summary in the background before the context window
  fills". window 200000(debug log의 `effectiveWindow=180000`)에서 debug log의 순서:
  `precomputed compact: started (main, 60 msgs, ~153762 tok, attempt 1, trigger estimate)` →
  57ms 뒤 `PreCompact:auto … completed` → 대화가 이어짐 → `autocompact: routing through reactive` →
  `precomputed compact: awaiting in-flight (main)` → `ready (main, 12662ms)` → `consumed (main, ready)` →
  SessionStart(`compact`). 설치할 때 PreCompact는 다시 오지 않는다: live 검증 한 run에서 PreCompact 10회 =
  계산 시작 10회, 설치 9회 = SessionStart(`compact`) 9회. boundary는 `precomputed: true`와, snapshot 뒤에
  온 message의 목록(`preservedMessages` — 원문 그대로 남는다)을 싣는다. 계산 시작 때 PreCompact를 막으면
  그 요약은 버려지고(log: `Precomputed compact blocked by PreCompact hook`) 뒤의 compaction 시도에서
  PreCompact가 다시 fire한다.
- ✅ **계산을 시작하는 지점은 일정하지 않다.** 2.1.334·window 200000: main은 `trigger estimate`로
  154–159K에서(compaction은 168–178K), subagent는 `arm gated (…, subagent_estimate)`가 찍히고
  `trigger api_response`로 153–174K에서 시작했다 — 그 첫 두 번은 compaction 지점 자체였다. 2.1.327의 실제 1M
  session(main 1·subagent 10 boundary, 모두 `precomputed`)에서 snapshot(보존된 첫 message 직전의 마지막
  답)은 5건이 compaction 47.6–50.3K 앞(917.6–920.7K 대 967–970K), 6건이 2.4–27.1K 앞이었다. 번들에서 그
  비율은 feature flag의 window별 표에서 오고 기본값은 0.2다.
- ✅ **compaction이 일어나는 크기는 model과 window가 같으면 좁게 모인다.** 1M session 11건의 `preTokens`
  966,986–973,502. window 200000의 live 검증 9건 164,619–178,307.

### 지시를 전달할 수 있는가

- ✅ **PostToolBatch의 `additionalContext`는 compaction 전에 agent에 닿고, agent는 따른다.** PostToolBatch는
  subagent 안에서도 `agent_id`와 함께 fire한다. 구현 live 검증에서 지시가 나간 시점의 마지막 답 →
  그 cycle의 compaction(`preTokens`):
  - main 6 cycle: 164,048 → 176,684 · 122,678 → 178,307 · 143,897 → 178,168 · 123,444 → 168,322 ·
    124,301 → 169,382 · 123,423 → 169,587. 첫 cycle은 기준이 아직 없어 PreCompact가 남긴 표시로
    나갔다(계산 시작 ~153,762). 지시마다 agent가 memory 문서를 갱신했고(첫 지시에 state 문서를 새로
    만들었다), compaction 직후의 batch에는 지시가 없었다.
  - subagent 4 cycle: 172,311 → 172,488 · 130,332 → 174,367 · 108,961 → 164,619 · 109,028 → (종료).
    첫 cycle은 계산이 compaction 지점에서 시작해 여유가 없었다 — 지시는 요약 뒤에 원문으로 남았다.
  - 지시는 기준(직전 compaction의 마지막 답)에서 60,000을 뺀 크기에 닿은 첫 batch에 나갔고, disk의 답이
    한 request 뒤진 batch에서는 한 batch 늦었다. batch 하나가 22K token인 이 run에서, 기준이 있는
    cycle의 지시와 compaction 사이는 34–56K였다.
- ✅ **PreCompact hook이 exit 0으로 낸 stdout은 요약 지시로 쓰인다**(공식 hooks 문서) — 미리 계산된
  요약에도. live 검증의 요약 9건(main 6·subagent 3, 모두 `precomputed`) 전부가 지시대로 memory의 경로를
  적었다.
- ✅ **subagent가 compact될 때도 SessionStart(`compact`)와 PostCompact가 그 `agent_id`로 fire한다.**
  compaction마다 `agent_type` 없는 별도 agent의 SubagentStop도 한 번 온다(요약 agent).
- ✅ **SubagentStop은 subagent의 끝이 아니라 turn의 끝이다.** 실제 subagent 하나가 `end_turn`으로 22회
  멈췄고 그중 2회는 compaction 지점 88K 안쪽이었다 — 재개된 subagent는 context를 그대로 쥔다.
- ✅ **호출된 skill 본문은 compaction 뒤 다시 붙는다**(공식 context-window 문서; 번들의 `invoked_skills`
  attachment).
- ✅ **hook stdin은 `{"session_id":"<id>","transcript_path":…`로 열린다** — subagent event는 `agent_id`·
  `agent_type`이 `permission_mode` 뒤에 온다.
- ✅ **마지막 답이 transcript 끝에서 1MB보다 멀 때가 있다.** 실제 transcript의 tool batch 15,603개 중
  181개 — 그 사이를 채운 것은 전부 image tool result였다(1MB를 넘는 row 19개).
- ❓ **idle compaction은 발동을 보지 못했다.** context 약 230K, `idleCompaction` on,
  `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS=100000`인 tmux 대화형 session을 80분 방치했으나 PreCompact가
  fire하지 않았다. 공식 문서는 그 compaction이 PreCompact의 `auto` matcher로 오고, 마지막 request 약 54분
  뒤(한 시간 prompt cache가 만료되기 전)에 온다고 적는다.

### harness에게 물을 수 있는가

- ✅ **hooks module(mod)은 공식 기능이고, 그 interface는 안정을 약속하지 않는다.** 공식 문서
  (code.claude.com/docs/en/plugins/mods/overview): "A mod is a plugin that changes how Claude Code looks and
  behaves. It's made of JavaScript or TypeScript event handlers" · "Mods are on by default. In the terminal,
  use Claude Code v2.1.287 or later." 문서에는 안정성 등급도 변경 정책도 없다. 엔진이 쓰는 타입 정의의
  머리말: "EARLY ACCESS: this surface may change between releases without notice." troubleshoot 문서:
  "`hooks modules are turned off in this process: the rollout switch served off` | Anthropic has turned
  installed mods off remotely." 관리 설정 `disableAllHooks`·`allowManagedModsOnly`도 막는다(admin 문서).
  CHANGELOG는 mod를 깨는 변경을 한 번 적었다(2.1.333).
- ✅ **엔진은 compaction 지점을 수치로 준다.** `$.session.usage({ breakdown: 'summary' })`의
  `context.breakdown.autoCompactThreshold` — 타입 정의: "The token count at which auto-compaction runs;
  absent when it is off." window를 환경변수로 200000에 두면 167,000(`autocompactSource` `env`), 설정
  `autoCompactWindow` 1000000이면 967,000(`settings`). 그 출처의 타입은 일곱이다: `env`·`settings`·
  `clientdata`(계정)·`experiment`·`model-default`·`unknown-model`·`auto` — 계정과 experiment는 어떤 설정
  파일에도 없다.
- ✅ **엔진은 마지막 `usage`에 그 뒤 더해진 것의 추정을 얹은 크기가 그 값에 닿을 때 compact한다.**
  기준 167,000에서 네 번: 마지막 답 157,281 → compaction 168,738 · 158,892 → 170,349 · 171,095 → 182,552 ·
  171,484 → 182,941(`session.compact`의 `tokensBefore`). 44KB tool result의 추정은 약 11.4K, 실제는 32.5K였다
  — 그래서 기준을 넘는 request 하나가 나갈 수 있다. main과 같은 model의 subagent는 같은 지점에서
  compact됐다. `$.session.usage()`는 session의 것이다: subagent의 step에서도 main의 수치를 낸다.
- ✅ **`turn.step`은 main과 subagent의 매 request에 fire하고 그 응답의 `usage`를 준다**(`e.agentId` — hook
  input의 `agent_id`와 같은 값). `session.compact`는 미리 계산(`precompute`)과 실제 compaction(`auto`)을
  별개로 알린다; classic PreCompact는 앞의 것에만, 그 hook 약 15ms 뒤에 온다.
- ✅ **module의 실패는 command hook에 닿지 않는다.** register에서 throw하는 module과 한 plugin에 둔
  PostToolBatch command hook은 23회 중 23회 돌았고, 화면에는 `hooks module did not load` 한 줄이 떴다.
  매 step throw하는 hook(없는 call)은 24회 모두 엔진이 건너뛰었다 — debug log: `hook failed: … (turn.step;
  skipped; its last next() run's result stands)`. 그 session의 loop는 launch·compaction·재정박을 정상으로
  마쳤다.
- ✅ **비용은 request당 약 9ms다.** 31 step의 중앙값: `$.process.hookEnv()` 0.7ms · `$.session.id()` 0.15ms ·
  `$.fs.exists()` 1.0ms · `$.session.usage({ breakdown: 'summary' })` 7.2ms(최대 20.6ms).
- ✅ **gauge가 있으면 session의 첫 cycle부터 지시가 앞서 닿는다.** 같은 anchor(tool batch 하나가 32K token),
  window 200000, 지시 → compaction(`preTokens`):
  - gauge: main 139,411 → 172,922(엔진의 요약 계산은 지시 5초 뒤 172,849에서 시작) · 둘째 cycle 110,146.
    subagent 124,835 → 170,095(계산 시작 157,707) · 둘째 cycle 128,008. 두 agent 모두 지시와 compaction
    사이에 memory를 썼다.
  - gauge 없음: main 171,885 → 183,449(계산이 시작된 그 batch — 사이에 request가 없었다) · 둘째 cycle
    175,563(disk의 답이 한 request 뒤진다). subagent 157,126 → 168,690.

### 판단

- 🔶 **compaction을 막지 않는다.** 막아서 버는 시간은 window를 한계에 맞춘 session에서 request 실패와
  맞바꾼 것이고, hook은 그 경우를 알아볼 수 없다. runner도 compaction hook의 exit를 0으로 고정한다.
- 🔶 **기준은 PreCompact가 아니라 compaction이 끝난 자리에서 읽는다.** PreCompact의 시점은 요약 계산의
  시작이고 그 지점은 움직인다. compaction 뒤의 SessionStart(`compact`)에서 transcript의 마지막 답을
  읽으면 그것이 compaction이 가져간 크기이고, 이미 disk에 있다. reading은 boundary row에서 탐색을
  끝낸다.
- 🔶 **지시는 그 기준의 60,000 token 앞에서 보낸다.** 폭은 실측이 아니라 운영 수치다: 1M window에서
  compaction까지 6%가 남았을 때 시킨 정비가 가장 좋았다는 owner의 경험. PreCompact가 남기는 표시는
  두 번째 조건이다 — 기준이 없는 첫 cycle의 유일한 예고이나, 여유는 요약이 얼마나 일찍 계산되기
  시작하느냐에 달렸다.
- 🔶 **지점은 harness에게 묻되, 그 답 위에 서지는 않는다.** gauge(hooks module)가 매 request 뒤 엔진의
  수치로 "6만 token 안"을 판정해 hook이 이미 읽는 표시를 남긴다 — 첫 cycle의 공백과 transcript의 한
  request 지연이 사라진다. 관측(기준 학습·PreCompact의 표시)은 지우지 않는다: interface가 early access라
  어느 release에서든 gauge가 말을 멈출 수 있고, 그때의 동작이 gauge 이전과 같아야 한다. 2026-12-02의
  판단(새 구성요소의 비용이 더 크다)은 첫 cycle의 공백을 가볍게 본 것이었다 — 기준이 session마다
  다시 배워지므로 그 공백은 모든 session의 첫 compaction이다.
- ❌ 설정을 해석해 지점을 계산하는 길 — 출처 일곱 중 둘이 server의 것이고 기본값은 release가 옮긴다
  (2.1.334). 틀려도 오류가 나지 않는다.

재측정 방법: 이 문서의 Method 그대로 — 기록 hook과 scratch project는 5분 안에 재구성된다. 번들 근거는
`requestCannotGoOut`·`FLUSH_INTERVAL_MS`·`precomputed compact: started` 문자열 주변을 dump해 다시 읽고,
live 근거는 `--debug-file`의 같은 문자열과 transcript의 `compact_boundary`·`hook_additional_context` row의
순서로 본다.
