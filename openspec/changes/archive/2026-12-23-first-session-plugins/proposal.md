# first-session-plugins

## Why

claude-automata를 쓰는 repository를 새 machine에 clone해 session을 열면 plugin 오류 넷이 뜨고 하나도 실리지 않는다
(#193). 사용자의 요구: 매번 update와 `/reload-plugins`로 풀던 이 일을 claude-automata 쪽에서 없애라.

까닭은 harness의 변경이다. 2.1.349(2026-12-16)부터 대화형 session은 repository의 settings가 켰을 뿐 설치되지 않은
plugin을 싣지 않는다 — 그 전에는 실었다. `claude -p`는 오류조차 없이 plugin 0개로 돈다. 오류 표시보다 나쁜 것은 그
session이 tx의 gate 없이 repository에 쓴다는 것이고, 그것을 말할 version-up도 함께 빠져 있다.

## What Changes

- **checkout이 제 plugin을 스스로 갖춘다.** init이 repository의 settings에 `SessionStart` hook 하나를 쓴다: 그
  settings가 켰는데 이 checkout에 없는 kit의 plugin을 project scope로 설치한다. harness는 session 시작의 hook이
  설치한 plugin을 그 session에 바로 싣는다(2.1.337·2.1.339) — 새 machine, 새 clone, 첫 prompt부터 전부 선다.
- **갖추기만 하고 아무것도 옮기지 않는다.** version은 machine이 마지막으로 본 catalog의 것이다: catalog를
  최신화하지 않고, 있는 설치본을 올리지 않고, 추적 파일도 사용자 settings도 쓰지 않는다. update는 여전히 사람의
  말로만 돈다.
- CI와 cloud session에서는 돌지 않는다.
- 수렴 기록이 그 hook도 data로 싣고, version-up이 그것으로 판정한다: 이미 채택한 repository는 이 release를 따라오라는
  안내를 듣고, init 한 번과 그 pull request 뒤로는 모든 clone이 스스로 선다.
- `INSTALL.md`: hook을 settings 항목에 적고, 설치한 plugin이 재시작 뒤에야 실린다는 낡은 문장을 고친다.

이슈가 권한 두 길은 택하지 않는다(근거는 design): init이 사용자 settings를 고쳐 user scope에 설치하는 것, 그리고
hook이 고치지 않고 알리기만 하는 것. 그래서 이슈가 먼저 정하라던 물음 — init이 사용자 settings를 고쳐도 되는가 — 은
답할 일이 없어졌다.

## Capabilities

### New Capabilities

- `checkout-plugins`: 채택한 repository의 checkout이 제 plugin을 갖추는 일 — 무엇을 언제 설치하고, 무엇을 건드리지 않는가.

### Modified Capabilities

- `init-cli`: init이 쓰는 hook, 수렴 기록이 싣는 내용.
- `landing-page`: `INSTALL.md`가 재시작을 요구하는 근거 — plugin은 열린 session에도 실리고(실측), 재시작이 필요한 것은 `model`이다.

## Impact

- `claude_automata/settings.py`(`HOOKS`·`merged`), `cli.py`(`record_convergence`), tests. root 0.15.0 → 0.16.0 (PyPI).
- `plugins/version-up/src/updater.py`(`satisfies`·`unconverged`), tests. 0.8.0 → 0.9.0.
- 이 repository의 `.claude/settings.json`, `.claude/rules/plugin-dev-isolation.md`.
- `INSTALL.md`, `ARCHITECTURE.md`, `README.md`·`README.ko.md`, `docs/research/`.
