# turn origin — 이 turn을 사람이 열었는지 무엇이 말해 주는가

- Date: 2026-12-29
- Question: 쉬는 loop 앞에서 사람이 묻고 읽을 때, 그 turn의 정지를 다른 정지와 가를 수 있는가 — (1) command hook의 입력이
  누가 turn을 열었는지 말하는가. (2) hooks module은 말하는가, 어떤 갈래로. (3) module을 둘로 나눌 수 있는가. ploop 결정
  30의 전제.
- Method: Claude Code 2.1.354. 사설 tmux socket의 scratch project에서 `claude --permission-mode bypassPermissions
  --plugin-dir <probe>`로 대화형 session을 띄우고, `CLAUDE_CONFIG_DIR`를 빈 directory로, `ANTHROPIC_BASE_URL`을 정해진 규칙대로
  답하는 local stub으로 돌렸다. probe plugin은 `UserPromptSubmit` command hook의 입력을 그대로 적고, hooks module의
  `prompt.submit`에서 `e.origin`·`e.turnId`·`e.command`를 적는다. turn은 여섯 갈래로 열었다: 친 글, 친 slash command, plugin
  monitor의 출력, 정지 hook의 `asyncRewake`(exit 2), 끝난 background subagent, 도는 turn 위에 친 글. 구현된 ploop은 같은 자리에서 쟀다
  (미뤄진 물음의 30분은 60초로 줄인 사본). 엔진이 plugin folder에 까는 타입 정의와 공식 hooks 문서를 같은 날 대조했다.

## 발견

- ❌ **`UserPromptSubmit`은 누가 열었는지 말하지 않는다.** 사람의 글과 `<task-notification>`에 똑같이 오고, 입력의 key는 언제나
  `cwd`·`hook_event_name`·`permission_mode`·`prompt`·`prompt_id`·`session_id`·`transcript_path`였다. 타입 정의는 `source`(`user`·
  `system`·`schedule_wakeup` …)를 적되 "Payloads may omit it while the field rolls out"이라 한다; 공식 문서에는 그 field가 없다.
- ✅ **`prompt.submit`의 `origin.kind`는 갈라 준다.** 친 글·slash command·도는 turn 위에 친 글은 `composer`, monitor의 출력·
  `asyncRewake`의 깨움·subagent의 완료는 `task-notification`. slash command에는 `command.name`이, 도는 turn에 든 것에는 `turnId`가
  함께 온다. 타입 정의의 나머지: `bridge`(Remote Control로 온 사람의 말), `scheduled-trigger`, `peer`·`peer-send-message`,
  `channel`, `auto-continuation`, `unclassified`, `plugin` …
- ❌ **plugin 하나에 hooks module은 하나다.** `hooks.json`의 `modules`에 둘을 적자 엔진이 plugin 전체를 싣지 않았다: "hooks.json
  'modules' names one hooks module per plugin; a second entry is refused". module 하나의 한 줄이 엔진의 검사에 걸리면 그
  file 전체가 실리지 않는다.
- ✅ **구현된 loop** (`end: own`·`rest: own`, monitor 하나, stub은 hold에 text로만 답한다). tool을 하나 쓴 사람의 물음: request 2,
  hold 0, 화면의 마지막은 답. tool 없는 말: 1. 그 뒤의 빈 event: 2(답 1, 미뤄진 물음의 답 1), 다음 빈 event: 1. tool을 쓴 물음 뒤의
  침묵: 줄인 대기가 지나자 hold 하나로 깨어 text로 답하고 쉬었다.
- ❓ `bridge`와 예약된 prompt, 다른 session의 message는 재지 않았다 — 타입 정의에 기댄다.

재측정 방법: 위 Method 그대로. `prompt.submit`의 hook에서 `$.process.run(["sh", "-c", "cat >> <file>"], { stdin })`로 적으면 된다.
