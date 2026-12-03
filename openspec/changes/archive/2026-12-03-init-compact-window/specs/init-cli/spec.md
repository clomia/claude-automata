## MODIFIED Requirements

### Requirement: Settings prerequisites

`init`은 target repo의 `.claude/settings.json`에 다음 전제조건을 merge-write해야 한다(SHALL): `alwaysThinkingEnabled=true`, `autoMemoryEnabled=false`, `autoCompactEnabled=true`, `model="opus[1m]"`, `autoCompactWindow=1000000`, `env.CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH="5"`. `autoCompactWindow`는 compaction window를 model의 한계까지 연다 — harness의 `auto`는 1M model을 400K에서 compact한다(2.1.334). `env` 전제조건은 mission worker들의 위임 tree 깊이를 harness default 표류(5→1→3, release마다 변동)로부터 pin하는 orchestration 환경 계약이다 — ploop loop 기계 자체는 depth 1에서 닫히며, 값 `5`는 nesting 도입 시(2.1.172) 공식 cap이다. `init`은 `permissions.defaultMode`를 쓰지 않아야 한다(MUST NOT) — harness는 project·local settings의 `bypassPermissions`·`auto`를 무시하고, 그 무시된 값이 user settings의 mode를 가린다 — `bypassPermissions`는 session을 Manual로, `auto`는 built-in default로 떨어뜨린다. 무인 run의 mode는 run 자신이 시작 시점에 검사한다(unattended-runs). 기존 `permissions.defaultMode`가 project scope에서 무시되는 값(`bypassPermissions`·`auto`)이면 제거해야 한다(SHALL) — 이전 init이 쓴 값의 수렴이다. 그 밖의 값은 보존한다. `init`은 `idleCompaction`을 쓰지 않는다 — idle compaction은 운영자의 설정이다. 기존 파일의 다른 key와 `permissions`·`env`의 다른 하위 key는 보존해야 한다(MUST). 재실행은 idempotent해야 한다(MUST).

#### Scenario: settings 파일 부재
- **WHEN** `.claude/settings.json`이 없는 repo에서 init을 실행하면
- **THEN** 전제조건 key 전부(`env.CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` 포함)를 담은 파일이 생성되고, `permissions.defaultMode`는 없다

#### Scenario: 기존 settings 보존
- **WHEN** 무관한 key(`statusLine` 등)·`permissions.allow`·기존 `env` 항목을 가진 settings가 이미 있으면
- **THEN** 무관한 key·`permissions.allow`·기존 `env` 항목은 그대로 남고 전제조건 key(신규 `env.CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` 포함)만 설정된다

#### Scenario: 무시되는 mode의 수렴
- **WHEN** 이전 init이 쓴 `permissions.defaultMode="bypassPermissions"`가 있는 settings에서 init을 실행하면
- **THEN** `permissions.defaultMode`가 제거되고 `permissions`의 다른 하위 key는 남는다

#### Scenario: nested-subagent depth 확보
- **WHEN** init이 완료되면
- **THEN** settings의 `env.CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`가 `"5"`로 설정되어 mission worker들의 위임 tree 깊이가 harness default 표류와 무관하게 고정된다

#### Scenario: 재실행 수렴
- **WHEN** init을 두 번 실행하면
- **THEN** 두 번째 실행 후 파일 내용이 첫 실행 결과와 동일하다

#### Scenario: idle compaction은 운영자의 것
- **WHEN** `idleCompaction`을 정한 settings에서, 또는 정하지 않은 settings에서 init을 실행하면
- **THEN** 그 key는 실행 전과 같다
