# Tasks — idle-compaction-off

## 1. init

- [x] 1.1 `PREREQUISITES`에 `idleCompaction: false`, INSTALL.md 공개, test, root version 0.4.0 → 0.5.0

## 2. ploop

- [x] 2.1 `unmet_prerequisites`에 `idleCompaction is False`와 fix line, tests, 결정 18, version 0.60.0 → 0.61.0

## 3. 이 repo

- [x] 3.1 `.claude/settings.json`에 `idleCompaction: false`

## 4. Verification

- [x] 4.1 root·ploop `pytest`, `ruff`, `openspec validate --strict`, INSTALL 공개 검사
