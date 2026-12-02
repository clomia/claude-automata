# Tasks — harness-audit

## 1. ploop

- [x] 1.1 `main.py`: `post_tool_batch`(marker + 정비 판정), `worked_since_arm`, `write_round_slice`의 제외,
      `BARE_STOP_LINE_THRESHOLD` 제거
- [x] 1.2 `state.py`: `tool_batch_path`(launch reset에 포함), `__main__.py`·`hooks.json`·`bin/ploop-hook`의 entry 이름
- [x] 1.3 Tests + version 0.62.0 → 0.63.0

## 2. Marketplace

- [x] 2.1 네 `plugin.json`: `engines`, version
- [x] 2.2 root test: 네 manifest의 범위가 하나

## 3. Canon

- [x] 3.1 `plugins/ploop/ARCHITECTURE.md`: 결정 24·19, 기술 risk, 흐름도, 표, 파일 map
- [x] 3.2 root `ARCHITECTURE.md`: 하위 호환 비목표
- [x] 3.3 `docs/research/bare-stop-signal-2026.md`, 종전 조사 기록의 archive banner

## 4. Verification

- [x] 4.1 네 plugin과 root의 `pytest` + `ruff` green, `openspec validate --strict` green, `claude plugin validate` 통과
- [x] 4.2 live: `--plugin-dir`로 실은 advisor loop 둘 — 작업 round들은 anomaly 0으로 지나갔고 round slice에
      request 기록 row가 없었다(transcript에는 17개). tool을 한 번 쓴 뒤 답만 하는 drill에서는 첫 무응답 정지에
      decline notice, 두 번째에 "two consecutive anomalous rounds"로 loop가 끝났다
