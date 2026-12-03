# agent-update

## Why

marketplace가 release를 낼 때 설치마다 놓인 상태가 다르다: plugin만 뒤처진 곳, catalog가 먼저 최신화되어
plugin이 load에 실패하는 곳(kit이 아무 말도 못 한다), plugin은 올렸으나 도구·settings·기억의 형태가 뒤처진 곳,
repository가 스무 개인 machine, 사람이 없는 fleet, Claude Code나 uv가 낡은 machine. 지금은 상태마다 사람이
할 일이 다르고 — `/plugin` UI에서 plugin마다 update, 재시작, command 입력 — 그 순서를 사람이 알아야 한다.
owner(2026-12-03): 이미 많은 사람이 쓴다. 복잡한 일을 사람에게 시키지 말고 agent가 알아서 진행하게 하라 —
다양한 machine과 사람을 배려하는 설계로.

## What Changes

- **init이 결정론적인 update 전부다.** plugin을 건드리기 전에 Claude Code가 plugin이 도는 release 이상인지
  보고(낮으면 catalog를 그대로 둔다), catalog를 최신화한 뒤 machine의 모든 설치본을 발행된 version으로
  올린다 — catalog는 machine의 것이어서 뒤에 남은 설치본은 load에 실패할 수 있다. 종전에는 `claude plugin
  update`를 쓰지 않았다(scope를 못 찾고 실패에도 exit 0이었다); 2.1.335에서 실측하고 뒤집는다.
- **사람에게는 command 하나.** session 시작의 안내가 무엇이 뒤처졌든 `/version-up:update`를 가리킨다
  (`/plugin` UI가 아니다). `converge`는 그 이름이 된다 — 이제 plugin update까지 하는 일이고, 누구나 아는 말이다.
- **agent에게도 말한다.** 같은 session 시작이 agent에게 무엇이 뒤처졌는지, 그것이 사용자의 동의 뒤에
  agent의 일임을 context로 건넨다: 한 번 알리고, 무인 run이면 그대로 두고 보고한다. 줄을 읽지 않는
  사람도 다른 언어를 쓰는 사람도 agent에게서 듣고 동의만 하면 된다.
- `INSTALL.md`: plugin을 올리는 것이 init의 일임을, 다른 repository의 plugin도 같은 실행이 올림을, plugin이
  load에 실패할 때도 이 문서를 다시 읽음을 적는다.

## Capabilities

### New Capabilities

(없음)

### Modified Capabilities

- `init-cli`: 설치본의 update, Claude Code 판정, plugin cache 수렴과 oracle.
- `update-convergence`: 안내가 가리키는 command, agent에게 건네는 context.
- `landing-page`: INSTALL.md의 plugin 술어.

## Impact

- `claude_automata/plugins.py`(`update`·`published`·`ensure_claude`), `cli.py`, `settings.py`, tests.
  Root 0.9.0 → 0.10.0(PyPI).
- `plugins/version-up`(`src/updater.py`, `skills/update`, hooks, runner, manifest, tests). 0.5.0 → 0.6.0.
- `INSTALL.md`, ARCHITECTURE.md.
