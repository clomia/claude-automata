# held wake — 한도가 선 동안 깨움은 언제 turn을 열지 않고, 무엇은 그래도 여는가

- Date: 2027-01-03
- Question: 구독의 한도에 거절된 session에서 — (1) `asyncRewake`의 깨움은 언제 turn 없이 대화에만 적히는가. (2) plugin이 그것을 알 수 있는가.
  (3) 그래도 turn을 여는 길이 있는가. (4) 그 길이 Claude Code의 자동 재개를 깨는가. ploop 결정 19의 전제.
- Method: Claude Code 2.1.354. `tests/live_session.py`의 자리(빈 `CLAUDE_CONFIG_DIR`, localhost의 stub model, terminal 위의 대화형 session)에서
  `CLAUDE_CODE_OAUTH_TOKEN`에 지어낸 token을 주었다. stub은 429에 `x-should-retry: false`와 `anthropic-ratelimit-unified-status: rejected`,
  `-representative-claim: five_hour`, 언제나 같은 `-reset`을 싣는다. probe plugin이 prompt와 turn의 hook event를 적고, `$.clock.every`에서
  `$.prompt.submit`을 냈다. 자동 재개는 reset을 20초에서 50초 앞에 두고 그 뒤 150초 이상을 보았다.

## 발견

- ✅ **한도를 안 뒤의 첫 깨움은 turn을 열고, 그것도 거절되면 그 뒤의 것은 붙들린다.** 깨움은 agent의 알림이든 `asyncRewake`든 같다. 붙들린 것은
  대화에 적히고 request는 없다. agent 없이 file 둘만으로도 일어난다.
- ✅ **reset이 거절마다 다르면 붙들지 않는다**(1초 차이로도). API key의 429도 붙들지 않는다. stub으로 잴 때 놓치기 쉽다.
- ✅ **붙들렸다고 말해 주는 것은 없다.** `prompt.submit`과 UserPromptSubmit은 여느 때처럼 오고 `next`의 답도 같다. 없는 것은 `turn.start`·
  `turn.step`·정지뿐이다.
- ✅ **plugin의 `$.prompt.submit`과 친 글은 turn을 연다.** `prompt.submit` hook 안에서는 거절되고, 밖의 timer에서는 된다. 그것이 거절되면 다음
  깨움 하나는 다시 turn을 열었다.
- ✅ **자동 재개는 그대로다.** 여덟 번 모두 `quota_auto_resume_fired`와 재개의 turn이 왔다. reset에서 41초에서 101초 뒤였고, 그 사이 거절된
  turn의 수(둘에서 다섯)나 plugin의 prompt가 있었는지와는 무관했다. 104초에서 끝낸 두 번은 보지 못했다.
- ✅ **reset이 24시간보다 멀면** 메뉴가 뜨고 그 뒤에서는 깨움도 plugin의 prompt도 나가지 않는다.
- ❓ 실제 구독의 한도로는 재지 않았다.

재측정 방법: 위 Method 그대로.
