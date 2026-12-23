# Tasks — first-session-plugins

## 1. init

- [x] 1.1 `settings.HOOKS`와 그것을 두는 `merged`; tests: host의 hook 보존(같은 group 포함), 이전 형태의 교체, 재실행
- [x] 1.2 hook의 command를 stub `claude`로 `sh`에서 실행하는 test: 새 machine, 갖춘 checkout, 꺼 둔 plugin, 실패, CI·cloud
- [x] 1.3 `cli.record_convergence`가 hook을 싣는다; plugin과의 판정 binding test에 hook 표본
- [x] 1.4 root version 0.15.0 → 0.16.0, 이 repository의 `.claude/settings.json`에 hook

## 2. version-up

- [x] 2.1 `satisfies`·`unconverged`가 기록의 hook을 대조한다; tests
- [x] 2.2 version 0.8.0 → 0.9.0

## 3. 문서

- [x] 3.1 `docs/research/project-plugins-first-session-2026.md`, 대체된 발견을 가진 registry 기록의 banner
- [x] 3.2 `ARCHITECTURE.md`(결정·배제), `INSTALL.md`(hook, 재시작의 이유), `README.md`·`README.ko.md`, `plugin-dev-isolation` rule

## 4. Verification

- [x] 4.1 격리된 machine에서 이 branch의 CLI와 plugin으로 전 과정: init → commit → 새 machine의 새 clone(대화형·`-p`) →
      machine 수렴 → 그 machine의 다음 clone은 조용하다
- [x] 4.2 다섯 project의 `pytest`·`ruff`, `openspec validate --strict`
