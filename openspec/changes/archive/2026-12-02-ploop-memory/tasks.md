# Tasks — ploop-memory

## 1. ploop

- [x] 1.1 `state.py`: `memory_path`, `candidates_path`를 memory 안으로, `adopt_memory`(생성 + temp queue 이동),
      reset은 queue만
- [x] 1.2 `prompt.py`: `format_memory_notice`(memory 줄 + queue 줄) — launch notice·재정박·directive·hold
- [x] 1.3 `main.py`: launch와 매 정지의 `adopt_memory`, 주소 배달 경로 갱신
- [x] 1.4 `docent.py`·docent skill: 기록 표면에 memory
- [x] 1.5 launch skill: memory 규칙
- [x] 1.6 Tests + version 0.58.0 → 0.59.0

## 2. Canon

- [x] 2.1 `plugins/ploop/ARCHITECTURE.md`: Glossary(memory·candidates·hold), 상태 표, 결정 21·26·27, 수용한 한계
- [x] 2.2 root `MEMORY.md`: 기억 model

## 3. Verification

- [x] 3.1 ploop `pytest` + `ruff` green, `openspec validate --strict` green
- [x] 3.2 live: `--plugin-dir`로 실은 bypass session에서 launch가 memory를 만들고 주소를 배달, main이 그 안에
      쓰고, 정지의 hold/directive가 주소를 재배달
