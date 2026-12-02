# Claude 구독 사용 한도와 workflow 동시성 — refine fan-out의 전제

- Date: 2026-12-02
- Question: (1) 구독 plan의 5시간 한도는 폐지됐는가, 어느 plan에서인가. (2) 구독 사용의 처리량
  한도(사용량과 무관한 429 throttle)가 상향됐는가. (3) workflow runtime은 동시 agent 수와 usage limit을
  어떻게 다루는가 — refine workflow가 agent를 몇 개까지 동시에 돌려도 되는가의 전제.
- Method: 2026-12-02에 공식 page를 fetch해 원문을 대조했다 — Anthropic Help Center
  (support.claude.com), claude.com/pricing, @claudeai의 2026-10-30 공지, Claude Code 공식 문서
  (code.claude.com/docs의 workflows·costs·errors·sub-agents), Claude Code CHANGELOG(2.1.334까지).
  press·community 글은 판정 근거로 쓰지 않았다. refine의 과거 fan-out 거동은 이 repo의 git history
  (2026-07-26 직렬화 commit)에서 읽었다.

## 발견

- ✅ **5시간 한도 폐지는 verified Ultra 계정 한정이다.** Help Center "Using Claude Code with your Pro
  or Max plan"(support.claude.com/en/articles/11145838, 갱신 2026-10-30): "Pro and Max plans have a
  five-hour session limit and a weekly limit. Ultra plans have a weekly limit, and verified Ultra
  accounts don't have a five-hour session limit." claude.com/pricing: "Max gives you 5x the usage of Pro,
  every 5 hours and every week. Ultra gives you 10x the weekly usage of Pro, with no 5-hour limit for
  verified accounts." Ultra는 Max 20x의 새 이름이다 — @claudeai 2026-10-30: "Max 20x → Ultra … We're also
  removing the 5-hour limit for verified Ultra accounts, starting today with most existing subscribers.
  Newer accounts keep a temporary limit until they're verified … Weekly limits remain unchanged."
- ✅ **Team·seat 기반 Enterprise는 5시간 window를 유지한다.** code.claude.com/docs/en/costs: "each
  member's Claude Code usage draws from a per-seat allowance that resets on a rolling five-hour window
  and a weekly window."
- ✅ **CHANGELOG도 5시간 window를 현행으로 다룬다** — 2.1.312: "Changed usage limit messages to call the
  5-hour window the "5-hour limit" instead of the "session limit"".
- ❓ **구독 처리량 한도 상향의 공식 근거는 찾지 못했다.** 한도 수치도, 동시 agent 수의 권장값도 공표돼
  있지 않다. 공식 문서가 말하는 것은 거동뿐이다 — errors: "The API applied a short-lived throttle that is
  unrelated to your plan quota … As of v2.1.199 this is retried automatically with backoff before being
  shown, whichever way you authenticate."
- ✅ **workflow runtime의 동시 agent 상한은 16이고 user env로만 바뀐다.** workflows: "Up to 16
  concurrent agents by default, fewer when Claude Code has fewer CPUs available … To change the limit,
  set `CLAUDE_CODE_WORKFLOW_MAX_CONCURRENT_AGENTS` to a value from 1 to 256".
- ✅ **usage limit에 닿은 workflow agent는 실패하지 않고 기다린다 — 단 run당 두 번까지.** workflows:
  "When an agent hits your claude.ai usage limit, the run pauses rather than failing that agent. The
  agents that hit the limit wait for the reset, and no new agents start." 조건 중: "The limit resets
  within 24 hours. A weekly limit can reset further out." · "The run hasn't already waited twice. When
  it hits the limit a third time, the agent fails." 대화형 terminal session과 `autoContinueAtUsageLimit`이
  전제다(2.1.271+).
- ✅ **재개는 `parallel()` task가 agent를 여러 번 불러도 완료분을 되살린다.** workflows: "Before
  v2.1.305, completed agents could also run again when you relaunched an unedited script whose
  `pipeline()` items or `parallel()` tasks ran more than one agent each."
- ✅ **runtime 상한까지의 fan-out은 5시간 window를 끊었다.** 2026-07-26 직렬화 commit: `parallel()` 네
  지점이 peak 6~9로 돌았고 "burn rate가 limit을 조기 소진하고 실행이 중단됐다". 당시에는 usage limit
  대기가 없었다.
- 🔶 Judgment: refine은 한 stage의 독립 agent를 **폭 4**로 돌린다. 5시간 한도가 남은 plan에서 폭은
  총량을 늘리지 않고 소진 시점만 앞당기며, runtime 대기가 2회로 유한하므로 폭이 클수록 실패 구간에
  일찍 들어간다. 처리량 throttle은 상한을 알 수 없어 폭에 비례해 잦아진다고 본다. Apply가 직렬이라
  폭을 더 키워도 run 전체는 그만큼 줄지 않는다.
- ❓ 폭 4에서의 실제 소요 시간과 throttle 빈도는 미실측이다 — 첫 실사용 run이 재측정 지점이다.

재측정 방법: 위 URL들을 다시 fetch해 인용문을 대조한다. 폭의 실측은 refine run의 `/workflows` 기록
(agent별 시작·종료 시각, usage limit 대기 횟수)에서 읽는다.
