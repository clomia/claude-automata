# Tasks — ploop-compaction-prep

## 1. ploop

- [x] 1.1 `prompt.py`: `format_prepare_notice`·`format_summary_note`
- [x] 1.2 `state.py`: `briefed_path`·`compacting_path`·`thresholds_path`·`clear_cycles`(launch reset에 포함)
- [x] 1.3 `main.py`: `context_reading`(boundary에서 끝남)·`agent_transcript`·`window_caused`·`near_compaction`·
      `close_cycle`·`compact_note`·`compact_brief`·`prepare_command`, `reanchor`(cycle을 닫고 subagent는 제외)
- [x] 1.4 `hooks.json`·`__main__.py`·`bin/ploop-hook`(fast path·uv 부재 차단·compaction entry의 exit 0),
      skill `prepare-compact`
- [x] 1.5 Tests + version 0.59.0 → 0.60.0

## 2. Canon

- [x] 2.1 `plugins/ploop/ARCHITECTURE.md`: 결정 28, Hooks 표, 상태 표, 수용한 한계, 파일 map
- [x] 2.2 `docs/research/compaction-gate-2026.md`
- [x] 2.3 README.md·README.ko.md와 site 두 page의 command 목록: `/ploop:prepare-compact`

## 3. Verification

- [x] 3.1 ploop `pytest` + `ruff` green, `openspec validate --strict` green, mutation 21종 중 동치 1종만 생존
- [x] 3.2 live: `--plugin-dir`로 실은 session(window 200000)에서 main 6 cycle·background subagent 4 cycle —
      기준이 있는 cycle은 지시가 compaction 34–56K 앞에 닿아 memory가 갱신됐고, compaction 직후의 batch에는
      지시가 없었으며, subagent는 자기 transcript로 재어지고 anchor를 받지 않았다
