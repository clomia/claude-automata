# init-compact-window

## Why

Claude Code 2.1.334부터 compaction window의 기본값 `auto`는 1M model을 400K에서 compact한다(약 367K).
이 kit의 autonomy는 context가 늘 모자란다 — owner 결정 2026-12-03: window의 하한은 800K이고, model의 한계까지
쓰던 종전 동작이 낫다. init은 `model`을 `opus[1m]`으로 정하면서 그 1M을 쓰게 하는 설정은 남겨 두고 있었다.

## What Changes

- **init**: `autoCompactWindow: 1000000`을 쓴다 — 1M model은 종전처럼 약 967K에서 compact된다(실측
  2026-12-03, 2.1.334: threshold 967,000, source `settings`). window는 model의 한계를 넘지 않으므로(공식 API 문서) 작은
  model에서는 한계가 그대로 window다.
- launch의 prerequisite는 아니다: loop는 어떤 window에서도 성립한다(ploop 결정 18 — 구조적 전제만 요구한다).
- 이 repo의 `.claude/settings.json`과 INSTALL.md의 공개 목록에 그 값을 더한다.

## Capabilities

### New Capabilities

(없음)

### Modified Capabilities

- `init-cli`: Settings prerequisites에 `autoCompactWindow=1000000`을 더한다.

## Impact

- `claude_automata/settings.py`(`PREREQUISITES`), INSTALL.md, test. Root version 0.6.0 → 0.7.0(PyPI 배포).
- `.claude/settings.json`.
