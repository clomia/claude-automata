# adoption-scope

## Why

version-up 0.6.0의 session 시작 안내는 "plugin을 실은 session은 kit을 채택한 repository에 앉아 있다"고
전제했다. 거짓이다: user scope로 설치한 plugin은 machine의 모든 session에 닿는다. 실측(2.1.335): 채택한
적 없는 git repository에서 session을 열 때마다 "뒤처졌다"는 안내가 나오고, 처방은 `init` — 그 repository의
settings를 쓰고 plugin을 project scope로 설치하는, 곧 채택 — 이다. 같은 뿌리의 오경보가 하나 더 있다:
수렴 기록이 checkout 경로에 시각으로 남아서, 수렴한 repository의 linked worktree가 매번 뒤처졌다고 듣는다
(harness는 plugin을 켠 directory마다 설치본을 새로 만든다 — 같은 version의 새 설치본이 "변화"로 읽힌다).

## What Changes

- **수렴은 채택한 repository의 것이다.** 채택 = 그 repository의 settings가 marketplace의 plugin을 켰다.
  그 밖의 session은 발행본보다 뒤일 때만 듣고, 그때의 일은 machine만의 것이다.
- **`claude-automata update`** — init에서 repository의 몫을 뺀 것: 도구, Claude Code 판정, machine의 모든
  설치본의 update, user scope의 회수. settings를 쓰지 않고, project scope로 설치하지 않고, 기록하지 않는다.
  repository 밖에서도 돈다. `/version-up:update`와 session 시작의 context가 자리에 따라 둘 중 하나를 건넨다.
- **기록은 수렴한 version이다**(시각이 아니다), key는 repository의 main working tree(없으면 git
  directory) — linked worktree가 같이 쓴다. session이 기록보다 새 plugin을 돌 때만 뒤처진 것이다.
- init의 plugins 줄이 update를 설치본이 놓인 자리별로 묶는다(첫 실전에서 12건이 절대 경로와 한 줄로 나왔다).
- `INSTALL.md`: update가 채택한 repository의 것임과, 그 밖에서의 `update`.

## Capabilities

### New Capabilities

(없음)

### Modified Capabilities

- `update-convergence`: 안내의 조건(채택, version 기록), command와 context가 건네는 일.
- `init-cli`: 수렴 기록의 내용과 key, `update` command.
- `landing-page`: INSTALL.md가 밝히는 update의 범위.

## Impact

- `claude_automata/cli.py`(`update`·`machine`·`home`·`record_convergence`), `plugins.py`(`ensure_plugins`·
  `update`·`retire`가 repository 없이도 돈다, 줄의 묶음), tests. root 0.10.0 → 0.11.0 (PyPI).
- `plugins/version-up/src/updater.py`(`repository`·`adopted`·`unconverged`·`work`), tests. 0.6.0 → 0.7.0.
- `INSTALL.md`, `ARCHITECTURE.md`.
- 종전 형식의 기록(시각)은 기록 없음으로 읽힌다: 수렴했던 repository가 한 번 더 듣고, 다음 init이 고쳐 쓴다.
