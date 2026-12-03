# idle-prerequisite-withdrawn

## Why

ploop 0.61.0은 `/ploop:launch`·`/ploop:on`이 project settings의 `"idleCompaction": false`를 요구하게 했고, init은
그 값을 심었다(owner 결정 2026-12-02: idle compaction은 수행자에게 방해다). owner가 결정을 거뒀다(2026-12-03):
idle compaction은 loop의 구조적 전제가 아니다. 판정 — compaction 기계는 원인을 가리지 않고 성립한다: idle
compaction에도 PreCompact의 요약 지시와 compaction 뒤의 재정박이 걸리고, 기준 학습은 idle compaction을
걸러낸다. 잃는 것은 그 cycle의 사전 정비 지시 하나다(쉬는 agent에게는 tool batch가 없다). 반대로 그 요구는
값을 다른 scope에 두었거나 아직 두지 않은 project의 loop를 전부 막는다.

## What Changes

- **ploop**: launch·on의 prerequisite에서 `idleCompaction`을 뺀다 — 요구는 넷이다.
- **init**: `idleCompaction`을 쓰지 않는다. 이미 쓰인 값은 그대로 둔다(운영자의 설정이다).
- 이 repo의 `.claude/settings.json`과 INSTALL.md의 공개 목록에서 그 값을 뺀다.

## Capabilities

### New Capabilities

(없음)

### Modified Capabilities

- `init-cli`: Settings prerequisites에서 `idleCompaction=false`를 뺀다.

## Impact

- `plugins/ploop/src/main.py`(`unmet_prerequisites`), ARCHITECTURE.md(결정 18, 수용한 한계), tests. Version
  0.63.0 → 0.64.0.
- `claude_automata/settings.py`(`PREREQUISITES`), INSTALL.md, tests. Root version 0.5.0 → 0.6.0(PyPI 배포).
- `.claude/settings.json`.
