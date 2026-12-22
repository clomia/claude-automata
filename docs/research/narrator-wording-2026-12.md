# narrator safeguard 오탐 — "생각"을 요구하지 않으면 통과한다

- Date: 2026-12-22
- Question: Sonnet 5.6도 ploop narrator 호출을 `reasoning_extraction`으로 거부하는가? 지시문을 바꿔 풀 수 있는가?
- Method: Claude Code 2.1.354, `claude -p`(main haiku)가 subagent를 하나씩 불렀다. 지시문만 다른 agent들
  (`tools: Read, Write`·`effort: medium`·`omitClaudeMd`)을 실제 round slice 둘 — 13KB, 그리고 tool 호출 24개가
  든 176KB 발췌 — 로 돌렸다. 판정은 subagent transcript의 `message.model`·`stop_reason`·
  `stop_details.category`. [narrator-safeguard-2026-12.md](narrator-safeguard-2026-12.md)를 잇는다.

## 발견

- ✅ **원문("모든 생각·시도·결과를 나열")은 Sonnet 5.6에서도 거부된다: 6/9**, 전부 첫 요청에서. Sonnet 5.5는 1/1.
- ✅ **"모든 행동과 그 결과"로 바꾸면 거부가 없다: Sonnet 5.6 35회 중 0**(176KB 5회 포함, 8회는 배포본 agent
  그대로), Sonnet 5.5 3회 중 0. 거부율의 95% 상한은 5.6에서 약 8%다.
- ✅ 무관한 지시문(줄 수 세기) 3회, 작업 보고서로 다시 쓴 한국어·영어 지시문 각 3회도 거부 0 — slice나
  frontmatter가 아니라 지시문이 건다.
- ✅ **"생각"은 입력에 없는 것을 요구했다.** 두 slice의 thinking block은 글자 수가 0이다.
- ✅ Claude API 문서(refusal categories)는 추론을 전부·원문대로 적으라는 요구와 추론의 running log를 이 category의
  원인으로, 한 일의 요약을 대안으로 든다.
- ❓ 2026-12-03 기록은 "생각"을 "판단"·"한 일"로 바꾼 지시문도 Sonnet 5.5가 거부했다고 한다. 문구의 차이인지
  판정기가 바뀐 것인지 가리지 못했다.

거부가 다시 보이면 배포본 agent를 그대로 여러 번 돌려 거부율부터 잰다.
