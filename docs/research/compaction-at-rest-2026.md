# compaction at rest — turn 사이에 compaction을 걸 수 있는가, 무엇을 물어야 그 자리를 가르는가

- Date: 2026-12-29
- Question: 쉬는 loop가 스스로 고른 자리에서 compact하려면 — (1) plugin이 turn의 끝에서 compaction을 실행할 수 있는가, hook은 그것을
  무엇으로 듣는가. (2) 그 사이에 온 event는 사라지는가. (3) 어떤 물음이 잃을 것이 없는 자리를 그렇지 않은 자리와 가르는가. ploop
  결정 31의 전제.
- Method: Claude Code 2.1.354. (1)(2)는 사설 tmux socket의 scratch project에서 `claude --permission-mode bypassPermissions
  --plugin-dir <probe> --plugin-dir <ploop>`로 대화형 session을 띄우고, `CLAUDE_CONFIG_DIR`를 빈 directory로,
  `ANTHROPIC_BASE_URL`을 정해진 규칙대로 답하는 local stub으로 돌렸다. stub은 `usage`로 70만 token을 보고해 1M window의 72%를
  흉내 내고, 요약 요청에는 6초 뒤에 답하기도 한다. 침묵의 대기는 10초로 줄인 사본에서 쟀다. (3)은 지어낸 상황 여섯을 하나씩, 경위를
  모르는 subagent(Opus 5.6)에게 ploop이 실제로 싣는 hold와 함께 주고 부를지 말지를 한 번씩 물었다 — 종이 위의 판단이고, 긴 context를
  실제로 쥔 agent의 것이 아니다. 엔진의 타입 정의와 공식 hooks·mods 문서를 같은 날 대조했다.

## 발견

- ✅ **hooks module은 `turn.complete`에서 `$.session.compact()`를 부를 수 있다.** 그 hook 안에서 불러도, 200ms 뒤의 timer에서 불러도
  compaction 한 번이 끝까지 돌았다. 타입 정의: "between turns", "rejects while a turn runs".
- ✅ **command hook은 그것을 사람의 `/compact`처럼 듣는다**: PreCompact는 `trigger: "manual"`, 이어 SessionStart는 `source: "compact"`.
  window가 일으킨 compaction으로 읽히지 않으므로 compaction 지점의 관측이 흐려지지 않는다.
- ✅ **compaction 도중에 온 event는 끝난 뒤 제 turn을 연다.** 12초 걸린 compaction의 3초째에 온 monitor의 줄이 끝나자마자 turn을 열었다.
  monitor는 살아 있었다.
- ✅ **구현된 loop**: 정비 tool 하나 뒤에 부르고 끝난 turn은 compaction 하나, 그 뒤 같은 물음은 오지 않았다. 부른 뒤 tool을 쓴 turn,
  background shell을 남긴 turn, 부르지 않은 turn은 compaction 0.
- ✅ **"다시 이어받을 수 있는 기다림뿐인가"는 여섯을 모두 갈랐다.** 부른 셋: 모두 답했고 예약 하나만 남음, 초안이 file에 있고 사용자의 말을
  기다림, 답이 모두 ticket system에 있음. 두라고 한 셋: 설계 대화 중 사용자가 잠깐 자리를 비움, 상대의 push를 기다리는 반쯤 된 변경,
  이 대화에만 있는 표.
- ✅ **그대로 두어야 할 경우의 목록은 필요 없었다.** hold에서 그 목록을 빼고 넷을 다시 물었다: 초안은 부르고, 설계 대화와 반쯤 된 변경은
  두었다. 이 대화에만 있는 표는 먼저 file로 옮긴 뒤 부르겠다고 했다 — 그러면 이어받을 수 있다.
- ✅ **"열린 일이 없고 여기의 원문이 필요 없을 때만"은 앞의 셋 가운데 둘을 두라고 했다** — 남의 답을 기다리는 것을 열린 일로 읽었다.
- 🔶 한 turn의 끝이 두 번 알려지는 일은 여기서 보지 못했다. 다른 관측이 있어 실행 중에는 다시 부르지 않게 막아 둔다.
- ❓ 70만 token을 실제로 쥔 agent의 판단, 그리고 그런 compaction 뒤에 무엇이 남는지는 재지 않았다.

재측정 방법: 위 Method 그대로. compaction의 요청은 마지막 user text의 "Respond with plain text only"로 알아본다. `autoCompactWindow`를 1M으로
두지 않으면 harness의 `auto`(400K)가 먼저 compact한다.
