# openspec-2

## Why

tx가 pin한 OpenSpec CLI는 1.7.0(2026-07)이다. 그 뒤 열다섯 release가 나왔고 최신은 2.3.0(2026-12-02)이다.
owner 요청(2026-12-03): 의존성을 최신으로 올리고, CLI가 새로 떠맡은 것을 plugin에서 덜어낸다. 2.3.0의
`--strict`는 이 repo의 spec 15개 중 9개를 거부한다 — requirement 본문 500자 상한(1.14.1부터 warning),
placeholder Purpose(1.11.0부터) — 그리고 그 규칙은 설정으로 바꿀 수 없다. spec을 먼저 고쳐야 pin이 오른다.

## What Changes

- **pin 1.7.0 → 2.3.0** (`plugins/tx/src/openspec.py`, seed되는 `memory-check.yml`과 이 repo의 사본).
- **spec 재구성**: 500자를 넘는 requirement 13개를 행동 단위로 나눈다 — 10개는 옛 requirement를 지우고 새
  이름의 requirement 2–4개로 다시 싣고(scenario는 원문 그대로 옮긴다), 3개는 문장만 줄인다. placeholder
  Purpose 5개를 쓴다. 뜻은 바꾸지 않는다.
- **Node 하한 22 → 22.20** (CLI의 하한). init의 Node 판정이 major만 보던 것을 minor까지 본다 — init-cli
  spec의 `External CLI provisioning`은 "≥ 20"으로 남아 있었다.
- **plugin이 덜어내는 것**: archive 충돌 guard(CLI 1.8.0부터 쓰기 전에 거부한다 — 2.3.0 실측)와 apply
  skill의 별도 gate 단계(`instructions apply`의 `state`가 같은 gate이고, 미완 출력이 더는 upstream skill을
  가리키지 않는다).
- archive skill: archive가 새로 만든 capability의 placeholder Purpose를 그 자리에서 쓰게 한다.

## Capabilities

### New Capabilities

(없음)

### Modified Capabilities

- `init-cli`, `landing-page`, `ploop-completion-gate`, `ploop-docent`, `unattended-runs`: 긴 requirement를
  나눈다(REMOVED + ADDED).
- `ploop-deadline`, `ploop-memory`, `ploop-wake-integrity`: 문장을 줄인다(MODIFIED).
- `init-cli`: `External CLI provisioning`의 Node 하한.

## Impact

- `plugins/tx/src/openspec.py`, `references/memory-check.yml`, `skills/apply`·`skills/archive`, README, tests.
  Version 0.19.4 → 0.20.0.
- `claude_automata/provision.py`(Node 하한), tests. Root 0.7.1 → 0.7.2(PyPI).
- `.github/workflows/memory-check.yml`, MEMORY.md(seam 계약), `openspec/specs/**`(8개 spec + Purpose 5개).
- **tx가 seed한 다른 repository**: 다음 `/tx:open`의 seed가 workflow를 2.3.0으로 덮어쓴다 — 긴 requirement나
  placeholder Purpose가 있는 repository의 CI는 그것들을 고칠 때까지 red다.
