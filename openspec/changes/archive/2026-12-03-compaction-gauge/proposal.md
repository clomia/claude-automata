# compaction-gauge

## Why

정비 지시는 "그 model이 이 session에서 마지막으로 compact된 크기"의 6만 token 앞에서 나간다(결정 28). 그
기준은 session마다 첫 compaction이 끝나야 생기므로 **모든 session의 첫 compaction**은 PreCompact의 표시로만
예고된다 — 요약 계산이 시작된 뒤이고, 여유는 0–5만 token이다(실측: 지시와 compaction 사이에 request가 없던
cycle이 있었다). 기준이 있는 cycle도 transcript가 한 request 뒤져 그만큼 늦는다. owner 지적(2026-12-03):
복잡하고 불확실한 길이다 — 더 견고한 구조가 있는가. 있다: harness가 그 지점을 수치로 준다.

## What Changes

- **gauge**(`hooks/gauge.ts`, hooks module): armed loop의 agent가 request를 마칠 때마다 그 응답의 `usage`를
  엔진의 `autoCompactThreshold`에 대고, 6만 token 안이면 hook이 이미 읽는 표시(`compacting_{agent}`)를
  남긴다. main과, main과 같은 model의 subagent에 대해서만 말한다.
- **관측은 그대로 둔다**: 기준 학습과 PreCompact의 표시. hooks module의 interface는 early access다(무예고
  변경, 원격 차단, 관리 설정) — gauge가 말을 멈춘 release에서 동작은 이 변경 이전과 같아야 한다.
- Python의 판정 논리는 바뀌지 않는다: 표시의 쓰는 손이 하나 늘 뿐이다.

## Capabilities

### New Capabilities

(없음)

### Modified Capabilities

- `ploop-compaction-prep`: 지시가 나가는 조건에 harness의 수치를 더하고, 그 수치 없이도 loop가 성립함을
  요구로 적는다.

## Impact

- `plugins/ploop/hooks/gauge.ts`(신규), `hooks/hooks.json`(`modules`), `tsconfig.json`(엔진이 까는 타입을
  가리킨다), `src/main.py`·`src/state.py`(주석), tests(이름·폭의 binding). Version 0.65.0 → 0.66.0.
- ARCHITECTURE.md(결정 28, 상태·hook 표, 기술 risk 6, 파일 map), `docs/research/compaction-gate-2026.md`.
