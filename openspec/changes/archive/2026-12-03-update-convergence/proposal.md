# update-convergence

## Why

claude-automata의 설치는 네 자리에 걸친 상태다: plugin code, machine의 도구(uv·Python·Node·gh), repository의
설정과 seed 산출물, 기억의 형태(pin된 validator가 받는 spec). release는 넷 어디든 기대를 바꿀 수 있는데 plugin
update는 첫째만 옮긴다. **나머지가 뒤처졌음을 아무것도 탐지하지 않고, 그것을 따라잡는 행위에 이름이 없으며,
기대의 일부(uv의 낡음)는 어떤 oracle도 보지 않는다.** owner 검토(2026-12-03): 오래 쓰던 project와 machine이
이번 변경(Python 3.15·Node 26·OpenSpec 2.3.0·`autoCompactWindow`)을 받으려면 plugin update와 reload로는
모자라다 — 2026-12-02의 fleet 정지가 같은 구조였다(요구는 배포됐고 공급은 그대로였다).

이미 있는 것: 수렴의 정의(`INSTALL.md` — 절차가 아니라 상태), 결정론적 수렴(`init`의 도구·설정, 매 `/tx:open`의
seed, CI의 validate), 첫 hook의 Python 자동 설치. 없는 것은 셋이다 — 계기, 진입점, uv에 대한 oracle.

## What Changes

- **계기**: `init`이 수렴을 마칠 때 그 machine에 repository별 시각을 남긴다. version-up가 session 시작에
  그것을 이 session의 plugin이 마지막으로 바뀐 시각(`claude plugin list --json`의 `lastUpdated`)에 댄다 —
  뒤처졌거나 기록이 없으면 `/version-up:converge`를 알린다. update가 남아 있으면 그 안내가 먼저다.
- **진입점**: `/version-up:converge` — 사람이 부른다. 지시는 "INSTALL.md가 정의하는 installed state를 다시
  성립시켜라"와 그 문서의 주소이고, skill 본문이 아니라 확장의 context로 간다.
- **oracle**: `init`이 자신이 도는 interpreter가 final release인지 본다(pre-release면 uv가 낡은 것이다).
- `INSTALL.md`: update가 같은 상태로 수렴함을 밝히고, "설치된 plugin이 발행된 version이다"를 술어로 더한다.

- **이름**: `version-up-alert` → `version-up`. alert만 하던 때의 이름이다 — 수렴의 진입점을 얻었다. 옛 이름의
  설치본은 dependent의 update가 새 이름을 자동으로 들인 뒤에도 남아 매 session에서 load에 실패하므로(실측),
  `init`이 발행이 끝난 plugin을 거둔다: uninstall과 settings의 key 삭제.

## Capabilities

### New Capabilities

- `update-convergence`: 뒤처진 repository의 안내와 사람이 부르는 수렴.

### Modified Capabilities

- `init-cli`: 수렴 기록, Python 판정.
- `landing-page`: INSTALL.md가 update의 수렴 대상임.

## Impact

- `plugins/version-up`(옛 `plugins/version-up-alert`: `src/updater.py`, `hooks/hooks.json`,
  `bin/version-up-hook`, `skills/converge`, tests, manifest). Version 0.4.0 → 0.5.0.
- dependent 셋의 `dependencies`와 runner 주석: ploop 0.68.0, tx 0.22.0, refine 0.18.0. marketplace manifest, CI matrix.
- `claude_automata/cli.py`(기록), `provision.py`(Python 판정), `plugins.py`(회수), `settings.py`(옛 key), tests.
  Root 0.8.0 → 0.9.0(PyPI).
- `INSTALL.md`, ARCHITECTURE.md.
