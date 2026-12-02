# bare stop signal — tool을 쓰지 않은 round를 무엇으로 알아보는가

- Date: 2026-12-02
- Question: ploop의 bare 정지 판정(결정 24)이 딛던 transcript line 반입량이 아직 tool turn과 text-only
  turn을 가르는가. 가르지 못하면 무엇으로 대신하는가.
- Method: Claude Code 2.1.334. ① 이 machine의 session transcript 중 큰 것 60개에서 2.1.300 이후에 쓰인 turn
  664개를 2026-08의 측정과 같은 정의로 분류 — turn = 비-tool_result user message에서 다음 것 직전까지의 모든
  line, assistant content에 `tool_use` block이 하나라도 있으면 tool turn. ② 공식 hooks 문서(2026-12-02
  fetch)의 Stop·PostToolBatch 절. ③ 구현된 ploop을 `--plugin-dir`로 실은 live session의 debug log와 상태
  file. ④ 연속한 두 file 쓰기의 mtime 비교.

## 발견

- ❌ **line 수는 두 대역을 가르지 못한다.** bare turn n=136: min 5, p10 6, p50 10, p90 41, max 73. tool turn
  n=528: min 7, p10 18, p50 37, p90 141. 2026-08의 측정(2.1.233)에서는 bare 1–9, tool 23 이상이었다. T=15는
  bare turn의 긴 쪽을 working으로, 가장 작은 tool turn(7–11 line)을 bare로 읽는다.
- ✅ **원인은 transcript가 싣게 된 기록 row다.** 2.1.300부터 request마다 system prompt·tool·parameter가
  기록된다. bare turn 136개 안의 row: `data-flow-records` 307, `attachment` 250, `system` 237,
  `queue-operation` 201, `api-request` 132, `api-request-blob` 124. 한 session에서 `api-request*` 세 종류가
  byte의 약 25%였다. 이 row들은 `{"type":"api-request`로 시작하고 대화 row는 `{"parentUuid"`로 시작한다.
- ✅ **harness가 진전을 재는 기준은 tool 호출이다.** 공식 hooks 문서의 stop-block cap: "after stop hooks have
  continued the turn eight times in a row, Claude Code overrides the next block and ends the turn. The count of
  consecutive continuations resets each time Claude calls a tool."
- ✅ **PostToolBatch는 tool batch마다 한 번, 다음 request 전에 fire한다** — subagent의 것은 `agent_id`를
  싣는다(공식 문서). live session의 debug log에 main과 subagent의 PostToolBatch hook 실행이 104회
  기록됐다(중앙값 57ms).
- ✅ **구현된 판정의 live 확인.** 작업 round들에서 marker의 mtime이 token보다 4초쯤 뒤였고 anomaly는 0으로
  남았다. `true`를 한 번 실행한 뒤 답만 하게 한 drill에서는 정지 셋이 1–2초 간격으로 왔다: 첫 정지에
  directive, 둘째에 decline notice, 셋째에 "two consecutive anomalous rounds (in this one the directive went
  unanswered)"로 loop가 끝났다(phase는 advising — 재개 가능).
- ✅ **file의 mtime은 coarse clock이다.** 연속한 `touch`와 write가 같은 mtime을 받았다 — 수 ms 안의 두
  쓰기는 순서를 가릴 수 없다. tool batch와 그 뒤의 정지 사이는 model의 응답 하나(초 단위)다.
- 🔶 Judgment: **bare 정지 = arm 이후 main의 tool batch가 없는 round.** directive의 첫 줄이 tool
  호출이므로 정의가 바뀌지 않는다. hook이 찍는 marker의 mtime을 arm마다 다시 쓰이는 audit token의 mtime과
  견주고, 같은 값은 working으로 읽는다. marker가 없으면(hook이 fire한 적이 없다) 판정하지 않는다 — 판정
  장치가 죽었을 때 loop가 두 round 만에 끝나는 것보다 failsafe가 쉬는 편이 낫다.

재측정 방법: Method ①의 분류를 다시 돌린다 — 두 대역이 다시 갈라지더라도 판정은 event를 딛고 있으므로
바꿀 이유가 없다. marker는 armed loop의 plugin data directory에서 tool batch마다 mtime이 바뀌는지로 본다.
