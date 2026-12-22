# narrator safeguard 오탐 재측정 — 표현으로는 풀리지 않는다

> [ARCHIVE 2026-12] Sonnet 5.6에서 다시 재니 지시문으로 풀렸다. 계승:
> [narrator-wording-2026-12.md](narrator-wording-2026-12.md), 정본: ploop 결정 8. 재접지 대상 아님 — 질문이
> 소멸하거나 대체되면 삭제.

- Date: 2026-12-03
- Question: Sonnet 5.5가 ploop narrator 호출을 `reasoning_extraction`으로 거부하던 것(2026-10)이 Claude Code
  2.1.335에서 풀렸는가? 풀리지 않았다면 narrator 지시문의 표현을 바꿔 피할 수 있는가?
- Method: Claude Code 2.1.335, `claude -p`(main haiku)가 subagent를 하나씩 불러 결과를 받았다. (1) 대조군:
  실제 round slice로 `ploop:narrator`를 `model="sonnet"`으로 3회. (2) 표현: narrator와 같은
  frontmatter(`tools: Read, Write`·`effort: medium`·`omitClaudeMd`)에 `model: sonnet`을 둔 probe agent들 —
  본문만 다르다 — 을 thinking block이 든 작은 round 파일로 18회. 판정은 Agent 호출의 결과(완료, 또는
  "Sonnet 5.5's safeguards flagged this message").

## 발견

- ✅ **대조군 3/3 거부, 같은 category.** 2.1.312–2.1.319의 flagged message 처리 변경은 이 거부를 풀지 않았다.
- ✅ **한국어 본문은 12/12 거부.** 원문, "생각"을 "판단"으로 바꾼 것, metadata 목록에서 "서명"을 뺀 것, 서술
  대상을 "한 일"로 풀어 쓴 것, 첫 두 줄만 둔 것, 규칙을 하나씩만 둔 것(셋), 영어 머리+한국어 규칙, 한국어
  머리+영어 규칙 — 어느 문장이 남아도 거부됐다.
- ✅ **전부 영어인 번역은 흔들린다: 같은 본문으로 6회 중 2회 통과**(한 묶음에서 거부·통과·거부). 원문에 더
  가까운 영어("thought"·"signatures")는 2/2 거부.
- ✅ **거부가 첫 요청에만 오지 않는다.** 한 건은 도중에 왔다("Agent terminated early due to an API error").
- 🔶 걸리는 것은 낱말이 아니라 일 자체로 본다 — 다른 agent의 추론이 담긴 기록을 서술하는 것.
- 🔶 Judgment: **`claude-sonnet-5[1m]` pin을 유지한다**(owner 2026-12-03: 풀리지 않으면 Sonnet 5로 둔다 —
  어려운 역할이 아니다). 표현을 바꿔 alias를 따라가면 narrator의 성패가 불투명한 판정기의 변덕에 걸린다.

재측정 방법: 대조군 arm만 다시 돌린다 — 3/3 통과하면 pin을 alias로 되돌린다.
