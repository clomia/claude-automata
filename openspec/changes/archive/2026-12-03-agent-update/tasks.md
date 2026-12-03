# Tasks — agent-update

## 1. init

- [x] 1.1 `plugins.update`·`published`: machine의 설치본을 발행된 version으로, 현행은 건너뜀, tests
- [x] 1.2 `plugins.ensure_claude`와 그 아래에서 plugin 단계를 쉬는 `cli.init`, floor의 binding test
- [x] 1.3 root version 0.9.0 → 0.10.0

## 2. version-up

- [x] 2.1 command `update`(skill·hook·runner), 두 상태의 안내가 같은 command를 가리킴
- [x] 2.2 session 시작의 agent context, tests, manifest, version 0.5.0 → 0.6.0

## 3. 문서

- [x] 3.1 `INSTALL.md`, ARCHITECTURE.md

## 4. Verification

- [x] 4.1 격리된 config의 실제 CLI: user scope와 두 repository의 옛 설치본이 한 번의 실행으로 올라오고, 둘째
      실행은 아무것도 부르지 않는다
- [x] 4.2 이 machine의 실제 설치 기록으로 session 시작의 출력(사람의 줄, agent의 context)
- [x] 4.3 다섯 project의 `pytest`·`ruff`, `openspec validate --strict`
