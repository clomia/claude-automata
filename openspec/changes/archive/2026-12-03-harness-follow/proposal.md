# harness-follow

## Why

최초 요구의 한 축 — Claude Code의 변화를 조사해 kit에 반영한다 — 은 2.1.283→2.1.334의 changelog 요약 가운데
일부(#162)만 반영된 채 남아 있었다. 2.1.284–2.1.335를 다시 훑고 kit이 기록한 우회·한계를 오늘의 공식
문서에 대어 본 결과, ploop이 낡은 전제로 답하는 자리가 여섯 있다(전부 문서 원문이나 실측으로 확인).

- **없는 parameter를 지시한다.** 대화형 session의 subagent는 background로 시작하고 Claude는 기다릴 수
  없다(fork mode, 기본 on). directive는 advisor·narrator 호출에 `run_in_background=false`를 적는다.
- **아무것도 바꾸지 않는 설정으로 launch를 막는다.** thinking은 기본이 on이고 `alwaysThinkingEnabled: true`는
  no-op이다(settings reference). launch는 그 key가 없으면 거부하고 init은 그것을 쓴다.
- **정지 gate가 새 background 타입을 모른다.** `MCP task`의 완료는 Claude를 깨운다(mcp 문서) — gate의
  규칙상 붙들 타입인데 통과시켜, 결과를 거두기 전에 directive가 나간다.
- **launch rule이 사라진 차선을 가리킨다.** `Monitor`의 감시는 30분 안에 끝난다(2.1.271). rule은 server
  같은 process를 Monitor로 돌리라고 한다.
- **runner가 문서화된 값을 두고 입력의 모양에 기댄다.** hook의 환경에 `CLAUDE_CODE_SESSION_ID`가 있다
  (env-vars; 실측: stdin의 `session_id`와 같다). fast path는 stdin 첫머리의 모양을 읽는다.
- **docent가 Claude directory를 `~/.claude`로 고정한다.** `CLAUDE_CONFIG_DIR`을 쓰는 machine에서 transcript를
  찾지 못한다.

## What Changes

- directive의 두 호출에서 `run_in_background=false`를 뺀다 — 순서는 이미 background gate와 in-flight guard가 잡는다.
- launch의 요구에서 thinking을 뺀다(셋: nested subagent depth, auto compaction, bypass mode). init도 그 key를
  쓰지 않는다. 이미 쓴 repository의 값은 그대로다.
- 정지 gate가 `MCP task`를 붙든다.
- launch rule: 끝나지 않을 process는 background에 두지 말고 session에서 떼어 띄운다.
- runner의 fast path가 `CLAUDE_CODE_SESSION_ID`를 읽는다. `command_args`는 문서대로 문자열이다.
- docent가 `CLAUDE_CONFIG_DIR`을 따른다.
- ploop 정본: 결정 10·13·15·16·17·18·25·27과 risk 1을 확인된 사실에 맞춘다 — `Interrupt` event의 존재,
  usage limit 자동 재개의 상한, `permissions.denyInsteadOfPrompting`, data directory의 수명을 포함해.

## Capabilities

### New Capabilities

(없음)

### Modified Capabilities

- `init-cli`: init이 쓰는 settings 전제조건.
- `ploop-docent`: data dir와 transcript를 찾는 자리.

## Impact

- `plugins/ploop/`: `src/main.py`, `src/prompt.py`, `src/docent.py`, `bin/ploop-hook`, `skills/launch/SKILL.md`,
  `ARCHITECTURE.md`, tests. 0.69.0 → 0.70.0.
- `claude_automata/settings.py`, `INSTALL.md`, 이 repository의 `.claude/settings.json`, tests. root 0.11.0 →
  0.12.0 (PyPI).
