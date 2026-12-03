# marketplace-says

## Why

재조사가 낸 "지금은 공식 길이 있다"는 주장들 가운데 실측으로 성립한 둘과, 재측정으로 닫는 하나다.

- **발행이 끝난 plugin을 init이 이름으로 거뒀다.** 그 손은 init이 도는 repository와 user scope에만 닿아, 다른
  repository와 init을 돌리지 않는 machine에서는 옛 설치본이 매 session load에 실패한 채 남았다. marketplace
  manifest의 `renames`가 그 이름을 `null`로 적으면 harness가 catalog를 받은 machine마다 그 key를 settings의
  모든 scope에서 걷고 옛 설치본을 끈다(격리된 config의 실제 CLI 2.1.335로 실측).
- **narrator가 쓰지 않는 CLAUDE.md를 받았다.** 결정 12는 차단이 all-or-nothing이라 감수한다고 적었다 —
  agent frontmatter `omitClaudeMd`(2.1.271)가 그 한계를 거뒀다.
- **narrator의 model pin**은 "재측정되면 되돌린다"로 남아 있었다. 2.1.335에서 대조군을 다시 돌렸다: Sonnet
  5.5는 여전히 3/3 거부한다. pin은 그대로이고 기록에 날짜가 남는다.

## What Changes

- `.claude-plugin/marketplace.json`에 `"renames": {"version-up-alert": null}`. init의 자체 회수 —
  `settings.RETIRED`, settings key 제거, `plugins.retire`, plugins 줄의 `retired` — 를 지운다.
- `plugins/ploop/agents/narrator.md`에 `omitClaudeMd: true`.
- 정본: 발행이 끝난 이름은 marketplace가 말한다(`forceRemoveDeletedPlugins`를 켜지 않는 까닭 포함); plugin의
  `workflows/` 자리를 쓰지 않는 까닭; hooks module의 나머지 표면을 들이지 않는 까닭; 결정 12.

## Capabilities

### New Capabilities

(없음)

### Modified Capabilities

- `init-cli`: 발행이 끝난 plugin의 회수가 init의 일이 아니게 된다.
- `update-convergence`: marketplace가 발행을 끝낸 이름을 적는다.

## Impact

- `.claude-plugin/marketplace.json`, `claude_automata/settings.py`·`plugins.py`, tests. root 0.12.0 → 0.13.0.
- `plugins/ploop/agents/narrator.md`, `plugins/ploop/ARCHITECTURE.md`. ploop 0.70.0 → 0.71.0.
- `INSTALL.md`, `ARCHITECTURE.md`, `docs/research/narrator-safeguard-2026.md`.
- 옛 설치본은 uninstall되지 않고 꺼진 사본으로 남는다(종전의 init은 자기 손이 닿는 곳의 것을 지웠다).
