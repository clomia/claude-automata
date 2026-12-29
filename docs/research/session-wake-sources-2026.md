# session wake sources — 무엇이 idle session을 깨우고, 정지는 그것을 아는가

- Date: 2026-12-29
- Question: 할 일이 없는 loop를 쉬게 두려면 — (1) monitor와 예약된 wakeup이 정지 hook의 입력에 보이는가. (2) 그것이
  사라지면 session이 알게 되는가, 아니면 조용히 잠드는가. (3) 쉬지 못하는 own-end loop는 할 일 없는 깨움 하나에 얼마를
  쓰는가. ploop 결정 30의 전제.
- Method: Claude Code 2.1.354. 사설 tmux socket의 scratch project에서 `claude --permission-mode bypassPermissions
  --plugin-dir <probe>`로 대화형 session을 띄우고, `CLAUDE_CONFIG_DIR`를 빈 directory로, `ANTHROPIC_BASE_URL`을 local
  stub으로 돌렸다. stub은 Messages API의 SSE를 흉내 내어 마지막 user message에 맞는 규칙대로 text나 tool call 하나로
  답하고 request마다 한 줄을 적는다 — model의 판단을 빼고 harness와 hook만 잰다. probe plugin은 file 하나를 `tail -F`하는
  monitor(`experimental.monitors`)와, Stop·StopFailure·UserPromptSubmit의 입력을 그대로 적는 hook을 싣는다. monitor의 끝은
  셋으로 냈다: Monitor tool로 띄운 명령이 스스로 끝남, plugin monitor에 SIGTERM, SIGKILL. loop의 비용은 같은 자리에 ploop을 `--plugin-dir`로 더해
  쟀다(anchor는 `end: own`, stub은 hold에 text로만 답한다). 공식 문서(hooks·tools-reference·plugins/components·
  plugins-reference·scheduled-tasks)와 changelog를 같은 날 fetch해 대조했다.

## 발견

- ✅ **실행 중인 monitor는 정지 입력에 실린다.** `background_tasks`의 `{"type": "monitor", "status": "running",
  "description", "command"}`. plugin이 띄운 것과 Claude가 Monitor tool로 띄운 것의 모양이 같다. 공식 hooks 문서도 type의
  예에 `monitor`를 든다; 2.1.329 전에는 `shell`로 실렸다(changelog).
- ✅ **monitor의 출력 한 줄이 turn 하나를 연다** — `<task-notification>`의 `<event>`로.
- ✅ **monitor의 끝도 turn을 연다, 어떻게 끝나든.** 스스로 끝난 명령은 `status: completed`(마지막 출력과 한 알림),
  SIGTERM은 `failed (exit 144)`, SIGKILL로 죽은 `tail`은 `failed (exit 1)`. 그 turn의 정지 입력에는 그 monitor가 없다.
  Claude가 띄운 감시는 최대 30분에 끝나고 그때도 알림이 온다(tools-reference: "At the deadline the watch ends. Claude
  gets one notice").
- ✅ **예약된 wakeup은 `session_crons`에 실리고 idle session을 깨운다.** `CronCreate`의 one-shot은 `{"id", "schedule",
  "recurring": false, "prompt", "next_fire_at"}`로 보였고, 시각이 되자 그 prompt로 turn이 열린 뒤 목록에서 사라졌다.
- ✅ **own-end loop의 할 일 없는 깨움 하나는 request 아홉이다** (ploop 0.74.1). 첫 답 뒤에 hold 여덟이 이어지고, 아홉 번째
  정지에서 harness가 끊는다: "A hook blocked the turn from ending 9 consecutive times—overriding and ending turn". launch·
  event·사람의 한마디가 모두 같다. 정지마다 heartbeat timer가 하나씩 남았다(1분 안에 물러나기 전까지).
- ✅ **쉼을 선언한 loop에서는**(ploop 0.75.0) launch 2, 할 일 없는 event 1, tool 하나를 쓴 event 3(일 2 + 물음의 답 1), 사람의
  한마디 1, 남은 timer 0. monitor가 죽자 다시 매 정지가 붙들렸다.
- ❓ 정지 입력에 실리지 않는 깨움 — channel, 다른 session의 message — 은 재지 않았다. 문서가 정지 입력의 두 배열에 그것을
  적지 않는다.

재측정 방법: 위 Method 그대로 — stub은 `message_start`·`content_block_*`·`message_delta`·`message_stop`만 내면 충분하다.
