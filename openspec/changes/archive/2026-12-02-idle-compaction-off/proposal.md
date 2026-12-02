# idle-compaction-off

## Why

idle compaction은 한 시간쯤 쉰 conversation을 window와 무관한 크기에서 요약으로 바꾼다. 무인 loop의 agent는
배경 작업을 기다리는 동안 idle이다 — 그 사이에 context를 잃고, 일하지 않는 agent에게는 compaction 정비
지시(ploop-compaction-prep)도 닿지 않는다. owner 결정(2026-12-02): loop의 main과 그 worker 모두에서 무조건
끈다.

## What Changes

- **init**: 전제조건에 `idleCompaction: false`를 더한다 — project `.claude/settings.json`에 심겨 그
  directory에서 뜨는 session 전부에 미친다.
- **ploop**: `/ploop:launch`·`/ploop:on`의 prerequisite에 같은 값을 더한다 — 없으면 arm하지 않고 고칠 줄을
  안내한다. **BREAKING**: 이 key가 없는 project의 loop는 key를 넣기 전까지 launch·resume되지 않는다.
- 이 repo의 `.claude/settings.json`과 INSTALL.md의 공개 목록에 같은 값.

## Capabilities

### New Capabilities

(없음)

### Modified Capabilities

- `init-cli`: Settings prerequisites에 `idleCompaction=false`.

## Impact

- `claude_automata/settings.py`(`PREREQUISITES`), INSTALL.md, tests. Root version 0.4.0 → 0.5.0(PyPI 배포).
- `plugins/ploop/src/main.py`(`unmet_prerequisites`), ARCHITECTURE.md(결정 18·수용한 한계), tests. Version
  0.60.0 → 0.61.0.
- `.claude/settings.json`.
