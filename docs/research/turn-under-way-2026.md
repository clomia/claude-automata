# turn under way — turn이 도는지 무엇이 말해 주고, 정지와의 순서는 지켜지는가

- Date: 2026-12-29 · 실패한 turn은 2027-01-02
- Question: 쉬는 loop의 물음을 침묵 뒤로 미루려면 — (1) 누가 열었든 turn이 도는 것을 알려 주는 것이 있는가. (2) 정지 hook이
  거둔 표시는 그 뒤의 request보다 언제나 먼저 거둬지는가. (3) harness가 침묵을 이미 알려 주는가. (4) 미루면 잇달아 온 event의
  비용이 얼마나 주는가. (5) API가 실패한 turn의 끝은 무엇이 말해 주는가. ploop 결정 30의 전제.
- Method: Claude Code 2.1.354. 사설 tmux socket의 scratch project에서 `claude --permission-mode bypassPermissions
  --plugin-dir <probe> --plugin-dir <ploop>`로 대화형 session을 띄우고, `CLAUDE_CONFIG_DIR`를 빈 directory로,
  `ANTHROPIC_BASE_URL`을 정해진 규칙대로 답하는 local stub으로 돌렸다. probe plugin은 file 하나를 `tail -F`하는 monitor와,
  Stop hook의 시각, hooks module의 `turn.start`·`turn.step`·`turn.complete`를 적는다. 다른 Stop hook은 정지를 한 번 막는 plugin으로
  흉내 냈다. loop의 anchor는 `end: own`·`rest: own`이고 stub은
  hold에 text로만 답한다. 물음의 대기는 60초로 줄인 사본에서, 두 번은 줄이지 않고 쟀다. 공식 hooks·prompt-caching·mods 문서와
  changelog를 같은 날 fetch해 대조했다. 실패는 stub이 main이나 subagent의 request 하나에 429(`x-should-retry: false`)로 답해 냈다.

## 발견

- ✅ **`turn.step`은 main의 모든 request에 앞서 온다, 누가 turn을 열었든.** 친 글, slash command, monitor의 출력, monitor의 끝,
  `asyncRewake`의 깨움에서 모두 왔다. subagent의 것은 `agentId`를 싣는다(타입 정의).
- ❌ **`turn.start`만으로는 도는 turn을 모두 알 수 없다.** 정지 hook이 막은 정지는 새 `turn.start` 없이 이어진다. 그것에 기댄 사본에서는
  다른 plugin이 막은 정지 뒤의 65초짜리 tool 결과에 물음이 얹혔고, `turn.step`에 기댄 것에서는 오지 않았다.
- ✅ **정지 hook이 끝난 뒤에야 다음 request가 나간다.** 순서는 Stop → `turn.complete` → 다음 `turn.start` → `turn.step`이고, 막힌
  정지에서는 Stop → `turn.step`이었다.
- ✅ **session recap은 turn이 아니다**: `/recap`에도, terminal이 focus를 잃고 3분 뒤 스스로 도는 recap에도 `turn.start`와 `turn.step`이 오지
  않았고, 물음은 제때 왔다.
- ✅ **끊긴 turn에는 Stop이 오지 않는다** — `turn.complete`의 `reason: "aborted"`만 온다.
- ✅ **API가 실패한 turn에도 Stop이 오지 않는다** — StopFailure와 `turn.complete`의 `reason: "error"`가 온다. subagent의 실패에서는 둘 다 그
  agent의 id를 싣는다.
- ✅ **다음 turn은 `turn.complete`의 handler를 기다리고 StopFailure의 hook은 기다리지 않는다.** 대기하던 글이 있을 때 다음 turn의 첫 request는
  실패 0.04초 뒤에 나갔고 StopFailure의 command hook은 그 0.05초 뒤에 끝났다. handler를 2초 늦추자 다음 turn도 2초 늦었다.
- ✅ **거절된 깨움이 나른 글은 남는다**: 다음 turn의 request에 그대로 실렸다.
- ✅ **`idle_prompt` Notification은 침묵을 알리지만 이 물음에는 맞지 않는다** (공식 hooks 문서): 답이 끝나고 약 60초 뒤, 그 사이
  사람이 자판을 건드리지 않았을 때만 온다. 시간을 고를 수 없고, 쓰다 만 글 하나가 그것을 없앤다.
- ✅ **잇달아 온 event 셋**(4초 간격, 각각 tool 하나): 0.76.1은 hold 셋에 request 아홉, 미루는 loop는 마지막 뒤의 hold 하나에 request
  일곱. 그 뒤의 할 일 없는 event는 둘 다 request 하나다.
- ✅ **대기가 끝나는 시각에 turn이 돌고 있으면 물음은 오지 않았고**, 사람이 끊은 turn 뒤에도 오지 않았다. `/ploop:on`의 turn과 monitor가
  죽은 뒤의 정지는 곧바로 붙들렸다.
- ✅ **줄이지 않은 대기**: 두 번 다 물음의 request는 마지막 답의 request 240.2초 뒤에 나갔다 — 5분 안이다.
- ✅ **prompt cache의 수명은 둘이다** (공식 prompt-caching 문서): 구독의 포함 사용량 안에서 main 대화는 1시간, 그 밖은 — API key, 한도를
  넘겨 usage credit을 쓰는 구독 — 5분이다.
- ❓ 예약된 wakeup이 연 turn은 재지 않았다 — 타입 정의의 "one model request inside a turn"에 기댄다.

재측정 방법: 위 Method 그대로. hooks module에서 `$.process.run(["sh", "-c", "cat >> <file>"], { stdin })`로 적으면 된다. slash command는
붙여넣지 말고 쳐야 확장된다.
