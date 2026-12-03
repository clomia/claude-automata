# machine-record

## Why

수렴 기록은 checkout의 경로에 묶여 있었다(main working tree가 key). 수렴한 repository의 새 clone은 그 key가
없어서, settings가 byte 단위로 같아도 session 시작이 "뒤처졌다"고 말한다. 팀을 clone으로 편성하는 소비자가
kit의 최종 head를 적용하며 실측으로 드러냈고(팀의 checkout마다 무인 agent가 그 안내를 보고에 적는다), fleet은
같은 까닭으로 session마다 `update`를 돌려야 했다. 재현했다: 이 repository의 새 clone에서 안내가 나온다.

틀린 것은 key다. repository는 제 history로 수렴한다 — settings는 git으로 오고, 어느 checkout에서나 같다.
machine이 따로 가질 것은 도구와 plugin뿐이다. 그런데 기록은 "이 경로에서 init이 돌았다"를 적었다.

## What Changes

- **기록은 machine의 것이다.** `init`과 `update`가 machine의 수렴 뒤에 남긴다: 수렴한 plugin version들과,
  init이 settings에 쓰는 내용 — (key의 경로, 값)의 목록과 init이 걷는 값 — 을 data로. checkout을 가리키지
  않는다. `update`는 repository 밖에서도 남긴다.
- **판정은 checkout의 settings에 한다.** version-up은 session의 plugin을 기록의 version에, 눈앞 checkout의
  `.claude/settings.json`을 기록의 내용에 댄다. 수렴한 repository의 clone·worktree는 그 안에서 아무것도 돌리지
  않아도 조용하다.
- **init이 쓰는 내용의 home은 하나다**(`settings.requirements`): `merged`가 그 목록을 적용하고 기록이 그 목록을
  싣는다. plugin은 내용을 모른 채 대고, 두 판정이 같음을 test가 실제 기록 파일로 묶는다.
- `update`가 repository 안에서 내는 줄(`repository ok converged as it stands — recorded`, behind의 줄)은 그대로다
  — 이제 기록이 아니라 그 checkout이 어디 서 있는지를 말한다.
- 종전 형식의 기록은 기록 없음으로 읽힌다: 채택한 repository가 한 번 더 듣고, machine의 다음 init·update가 고쳐 쓴다.

## Capabilities

### New Capabilities

(없음)

### Modified Capabilities

- `update-convergence`: session 시작의 판정.
- `init-cli`: 기록의 내용과 writer, `update`가 repository에 대해 하는 말.

## Impact

- `claude_automata/settings.py`(`requirements`·`REFUSED`·`merged`), `cli.py`(`record_convergence`·`update`·`observe`;
  `home` 삭제), tests. root 0.14.0 → 0.15.0 (PyPI).
- `plugins/version-up/src/updater.py`(`repository`·`satisfies`·`unconverged`), tests. 0.7.0 → 0.8.0.
- `INSTALL.md`, `ARCHITECTURE.md`.
