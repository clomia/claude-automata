# ploop-rebalance

## Why

몇 주씩 도는 loop는 거의 다 두 pain point를 맞는다: 중간 점검과 anchor drift. 수행이 길어지면 지나온 길과
나아갈 길을 따져 보고 지금의 전략이 최적인지 검토해야 하는데, 그때마다 owner가 점검 요청을 손으로 써
넣는다. 더 나아가 anchor 자체가 낡는다 — 시도를 거듭하며 anchor가 가리키던 것보다 나은 방향을 알게 되기
때문이다. 그때는 plugin data directory의 anchor file을 직접 고치는 우회로를 쓴다.

## What Changes

- **`/ploop:rebalance [focus]`** — 사람 전용 skill. main agent에게 점검 brief를 배달한다: 지나온 길·나아갈
  길·현재 전략·anchor의 방향을 기록에서 검토하고, 전략은 memory에 반영하고, 사용자에게 보고한다. armed
  loop와 paused loop 모두에서 동작하고, loop가 없거나 advisor가 종결한 anchor에서는 차단된다.
- **anchor 개정** — rebalance가 열린 동안 main이 `amend-anchor` runner entry로 anchor 전문을 한 번 바꿀 수
  있다. rebalance 밖에서는 거부된다. loop의 종류(`end:`)는 바꿀 수 없다.
- **개정의 기록과 발효** — loop log에 `Anchor amended` entry가 남고, 이후 매 정지의 자기감사와 compaction
  뒤의 재정박이 개정본을 anchor로 부른다(launch skill 본문의 옛 원문이 compaction마다 돌아오기 때문).

## Capabilities

### New Capabilities

- `ploop-rebalance`: 사람이 부르는 loop의 중간 점검과, 그 안에서만 열리는 anchor 개정.

### Modified Capabilities

(없음)

## Impact

- `plugins/ploop/`: skill `rebalance`, `hooks/hooks.json`(UserPromptExpansion `ploop:rebalance`),
  `src/main.py`(`rebalance_command`·`amend_anchor`·`awaits_background`·`command_text`, `stop`·`reanchor`),
  `src/prompt.py`(`format_rebalance_brief`·`self_audit`, `format_anchor_notice`·`format_hold`·
  `format_directive`), `src/state.py`(`amend_token_path`·`amended_path`), `src/__main__.py`, `bin/ploop-hook`,
  ARCHITECTURE.md(결정 29), tests. Version 0.61.0 → 0.62.0.
- README.md·README.ko.md, `site/index.html`·`site/ko/index.html`.
