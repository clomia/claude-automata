# ploop-compaction-prep

## Why

loop의 memory(ploop-memory)는 낡으면 해롭다. compaction은 그것을 바로잡을 원본 context를 가져가고, 그 뒤의
agent는 낡은 기억을 의심 없이 따른다. 지금은 사람이 compaction 직전마다 "기억 문서를 검토하고
최신화하라"를 직접 넣어야 하고, 무인 loop의 자동 compaction 앞에는 그럴 사람이 없다. main만이 아니라
위임받은 worker도 같은 일을 겪는다.

원안은 "auto-compaction 지점까지 남은 context가 일정 이하일 때 지시를 넣는다"였다. 조사 중에 hook이
compaction을 막아 붙드는 길(PreCompact block)을 검토했으나, owner의 지적대로 model 한계에서 session을 잃을
수 있음이 번들 분석으로 확인되어 닫았다(`docs/research/compaction-gate-2026.md`).

## What Changes

- **`/ploop:prepare-compact`** — 사람이 `/compact` 앞에 부르는 skill(사람 전용). agent에게 정비 지시를
  배달한다. loop를 launch한 적 없는 session에서는 차단.
- **자동 compaction 앞의 같은 지시** — armed loop의 agent(main·subagent)가 compaction 지점에 6만 token 안으로
  다가오면 hook이 같은 문구를 한 번 보낸다. 기준이 아직 없는 첫 compaction에는 harness가 그 compaction을
  시작한 것이 신호다. compaction을 붙들지 않는다.
- **지점은 관측으로 안다** — window가 일으킨 compaction이 가져간 context 크기를 model별로 기록해 다음
  cycle의 기준으로 쓴다. 설정 해석을 따라 하지 않는다.
- **요약에 memory를 알린다** — 매 compaction의 요약 지시에 "memory의 경로와, memory가 아직 담지 못한 것을
  적어라"를 싣는다. 지시가 닿지 못한 cycle의 안전망.
- **fix: 재정박은 main의 compaction에만** — subagent가 compact될 때도 SessionStart(compact)가 fire해 worker에게
  anchor가 주입되고 있었다(Claude Code 2.1.323부터).

## Capabilities

### New Capabilities

- `ploop-compaction-prep`: compaction 앞의 memory 정비 — 수동 skill, 자동 지시, 기준의 학습, 요약 지시,
  재정박의 대상.

### Modified Capabilities

(없음)

## Impact

- `plugins/ploop/`: `hooks/hooks.json`(PreCompact·PostToolBatch·UserPromptExpansion `ploop:prepare-compact`),
  `src/main.py`(`compact_note`·`compact_brief`·`close_cycle`·`prepare_command`·`context_reading`,
  `reanchor`), `src/state.py`(`briefed_path`·`compacting_path`·`thresholds_path`),
  `src/prompt.py`(`format_prepare_notice`·`format_summary_note`), `bin/ploop-hook`(armed 아닌 session의 tool
  batch fast path, compaction entry의 exit 0 고정), skill `prepare-compact`, ARCHITECTURE.md(결정 28), tests.
  Version 0.59.0 → 0.60.0.
- `docs/research/compaction-gate-2026.md`, README.md·README.ko.md, `site/index.html`·`site/ko/index.html`.
