# harness-audit

## Why

Claude Code 2.1.283 → 2.1.334 사이의 변화에 대한 감사. 관측 기반 의존 하나가 죽어 있었고, marketplace가
쓸 수 있게 된 manifest field 둘이 생겼다.

- **bare 정지 판정이 틀린다.** ploop은 정지 사이의 transcript line 증가(T=15)로 tool을 쓰지 않은 round를
  가려냈다. 2.1.300부터 transcript에 request 기록 row가 섞여 두 대역이 겹친다(bare turn 5–73 line, tool turn
  7 line부터): 작은 working round가 bare로 읽혀 두 번이면 loop가 잘못 끝나고, 긴 bare turn은 working으로
  읽혀 failsafe가 걸리지 않는다.
- **narrator의 round slice가 부푼다.** 같은 request 기록 row가 slice에 그대로 실린다.
- **"최신 Claude Code만"이라는 전제를 manifest가 말할 수 있다**(`engines`, 2.1.323).

## What Changes

- **bare 정지 = arm 이후 main의 tool batch가 없는 round.** PostToolBatch hook이 main의 batch마다 marker를
  찍고, 정지가 그것을 audit token과 견준다. marker가 없으면 판정하지 않는다.
- **round slice에서 request 기록 row를 뺀다**(line의 첫머리로 — message parsing 없음).
- **네 plugin의 manifest에 `engines`**(`claude-code >= 2.1.334`). 같이 생긴 `network.hosts`는 싣지
  않는다 — 강제도 소비자도 없고, plugin이 부르는 도구가 닿는 host를 보증할 수 없다.
- PostToolBatch entry의 이름이 하는 일을 따른다: `post-tool-batch`.

## Capabilities

### New Capabilities

(없음)

### Modified Capabilities

- `ploop-completion-gate`: working 정지와 bare 정지를 가르는 기준.

## Impact

- `plugins/ploop/`: `src/main.py`(`post_tool_batch`·`worked_since_arm`·`write_round_slice`),
  `src/state.py`(`tool_batch_path`), `src/__main__.py`, `hooks/hooks.json`, `bin/ploop-hook`, ARCHITECTURE.md
  (결정 24·19, 기술 risk, 표), tests. Version 0.62.0 → 0.63.0.
- 네 plugin의 `.claude-plugin/plugin.json`(tx 0.19.3, refine 0.16.1, version-up-alert 0.3.2), root test,
  root `ARCHITECTURE.md`(하위 호환 비목표).
- `docs/research/bare-stop-signal-2026.md`(신규), `docs/research/stop-turn-line-footprint-2026.md`(archive
  banner).
