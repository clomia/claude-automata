# failed turn end — API가 실패한 turn의 끝은 무엇이 말해 주고, 다음 turn보다 먼저 들리는가

- Date: 2027-01-02
- Question: 정지 없이 끝난 turn의 표시를 거두려면 — (1) 무엇이 그 끝을 알리고 subagent의 것과 갈리는가. (2) 어느 것이 다음 turn의 첫
  request보다 반드시 먼저 끝나는가. (3) 거절된 깨움이 나른 글은 어떻게 되는가. ploop 결정 30의 전제.
- Method: Claude Code 2.1.354. `tests/live_session.py`의 자리(빈 `CLAUDE_CONFIG_DIR`, localhost의 stub model, terminal 위의 대화형 session)에서
  ploop과 probe plugin을 `--plugin-dir`로 띄웠다. stub은 main이나 subagent의 request 하나에 429와 `x-should-retry: false`로 답한다. probe는
  Stop·StopFailure·Interrupt hook과 hooks module의 `turn.start`·`turn.step`·`turn.complete`를 적고, 밖에서 ploop의 상태 file과 inbox를
  0.03초마다 본다. 대기하던 글은 거절을 4초 늦추고 그 사이에 쳐서 냈다. 공식 hooks·mods 문서를 같은 날 fetch해 대조했다.

## 발견

- ✅ **실패한 turn에는 Stop이 오지 않고** StopFailure와 `turn.complete`의 `reason: "error"`가 온다. subagent의 실패에서는 둘 다 그 agent의 id를
  싣는다. 문서가 드는 `reason`은 `answer`·`aborted`·`refusal`·`error`다.
- ✅ **다음 turn은 `turn.complete`의 handler를 기다리고 StopFailure의 hook은 기다리지 않는다.** 대기하던 글이 있을 때 다음 turn의 첫 request는
  4.95초에, StopFailure의 command hook의 끝은 5.00초에 왔다. handler를 2초 늦추자 다음 turn도 2초 늦었다.
- ✅ **거절된 깨움이 나른 글은 대화에 남아** 다음 turn의 request에 그대로 실렸다.
- ✅ **사람이 끊은 turn 뒤에도 ploop의 표시는 남고**, 그 뒤 14초 동안 inbox의 file은 turn을 열지 못했다(0.83.1).
- ❓ 구독의 한도가 낸 실패는 재지 않았다 — 같은 `rate_limit`의 StopFailure로 온다는 문서에 기댄다.

재측정 방법: 위 Method 그대로.
