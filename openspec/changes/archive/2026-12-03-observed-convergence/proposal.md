# observed-convergence

## Why

수렴 기록의 writer는 init뿐이다. init을 돌릴 사람이 없는 machine — 채택한 repository를 checkout해 무인으로
도는 fleet worker — 은 기록을 가질 길이 없다: 매 session 시작이 "뒤처졌다"고 말하고, 무인 run의 agent는 그것을
매 보고에 적으며, 저절로 걷히지 않는다. 그런 machine의 checkout은 그대로여야 해서 init(settings를 쓴다)을
돌릴 수도 없다. repository 자신은 제 pull request로 이미 수렴해 있다 — 빠진 것은 machine이 그 사실을 적을
길이다. (소비자 fleet이 version-up 0.7.0을 읽고 지적했다, 2026-12-03.)

같은 독해가 하나 더 드러냈다: init은 제 marketplace entry를 통째로 갈아 써서, host가 그 entry에 둔 다른
key(`autoUpdate`)를 지웠다. kit은 auto-update를 쓰지 않지만 host의 선택을 지울 까닭은 없다.

## What Changes

- **`update`가 관측한 수렴을 기록한다.** repository 안에서 실행되고 machine의 수렴이 satisfied로 끝났을 때, init이
  그 repository에서 바꿀 것이 없으면(`.claude/settings.json`이 init이 쓸 내용과 이미 같으면) init과 같은 기록을
  남긴다. 읽을 뿐 쓰지 않는다. 바꿀 것이 있고 그 repository가 kit을 채택했으면 init이 수렴한다는 한 줄을 낸다;
  채택하지 않은 repository에서는 종전과 같다.
- **init은 marketplace entry의 `source`만 쓴다.** entry의 다른 key는 보존한다.
- `INSTALL.md`: 아무도 앉지 않는 machine이 기록을 얻는 길.

## Capabilities

### New Capabilities

(없음)

### Modified Capabilities

- `init-cli`: `update`의 기록, marketplace entry의 보존.

## Impact

- `claude_automata/cli.py`(`update`·`observe`), `settings.py`(`merged`·`adopted`), tests. root 0.13.0 → 0.14.0 (PyPI).
- `INSTALL.md`, `ARCHITECTURE.md`.
