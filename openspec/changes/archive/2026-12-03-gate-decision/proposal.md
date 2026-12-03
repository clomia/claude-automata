# gate-decision

## Why

tx의 CI 비용 장치(park·land, gate, light)는 repository의 workflow가 gate를 실어야 아낀다. 그 배선은 지금껏
어디에도 요구되지 않았다: seed는 잘못 단 gate만 보고하고, INSTALL.md의 installed state에는 gate가 없다 —
"무거운 CI를 가진 repo에 사람이 직접 달 일"로 남겨 두었다. 그래서 kit을 올린 repository는 stack으로 land해도
CI가 transaction마다 그대로 돈다. owner(2026-12-03): 복잡한 일을 사람에게 시키지 말고 agent가 하게 하라.

## What Changes

- `INSTALL.md`: 비용이 드는 CI job에 tx의 gate를 둘지를 repository 사용자의 결정 목록에 넣는다 — gate가 무엇을
  바꾸는지와 정의의 자리(`references/ci-gate.md`)와 함께. 설치하는 agent도, update로 이 문서를 다시 읽는
  agent도 그 결정을 묻고 workflow에 싣는다.
- root `ARCHITECTURE.md`: gate가 repository에 닿는 길이 설치 상태임을 적는다.

## Capabilities

### New Capabilities

(없음)

### Modified Capabilities

- `landing-page`: INSTALL.md가 담는 술어.

## Impact

- `INSTALL.md`, `ARCHITECTURE.md`. 코드와 plugin version은 그대로다.
