# runtime-latest

## Why

owner 요청(2026-12-03): Node와 Python(uv)도 의존성이다 — 전부 최신으로 올린다. kit은 Claude Code에 대해 이미
"최신만 지원한다"를 전제한다. runtime도 같은 자리에 둔다: 검증은 최신에서만 하고, 하한은 그 최신이다.
현재 Python 하한은 3.14(최신 stable은 3.15.2), init이 맞추는 Node 하한은 22.20(가장 새 LTS line은 26)이다.

## What Changes

- **Python 3.14 → 3.15**: 네 plugin과 root package의 `requires-python`, hook runner 넷이 uv에게 청하는
  interpreter(`uv run --python ">=3.15"`, 없으면 `uv python install 3.15`).
- **Node 22.20 → 26**: init이 PATH의 Node를 가장 새 LTS line에 맞춘다(그 아래면 사용자 영역에 최신 LTS를
  설치한다). hook runner는 Node version을 검사하지 않는다 — pin된 OpenSpec CLI 자체는 22.20부터 돈다.
- version-up-alert의 session-start 안내가 Python을 구하지 못한 원인으로 낡은 uv를 함께 든다.

## Capabilities

### New Capabilities

(없음)

### Modified Capabilities

- `init-cli`: `External CLI provisioning`의 Node 하한.

## Impact

- 네 plugin의 `bin/*-hook`·`pyproject.toml`, root `pyproject.toml`, `claude_automata/provision.py`, tests,
  `.claude/CLAUDE.md`(Python version), tx README, MEMORY.md. Version: ploop 0.67.0, tx 0.21.0, refine 0.17.0,
  version-up-alert 0.4.0, root 0.8.0(PyPI).
- **사용자 machine**: 새 release의 첫 hook이 Python 3.15를 내려받는다(실측 48초). 3.15 stable을 모르는 낡은
  uv는 3.15.0b1을 설치해 그 위에서 돈다(uv 0.11.17 실측) — `uv self update`가 답이다.
