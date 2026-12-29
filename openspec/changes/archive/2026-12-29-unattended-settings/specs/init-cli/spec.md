## ADDED Requirements

### Requirement: Init은 전제조건을 settings에 합쳐 쓴다

`init`은 target repo의 `.claude/settings.json`에 다음을 merge-write해야 한다(SHALL): `autoMemoryEnabled=false`, `autoCompactEnabled=true`,
`autoCompactWindow=1000000`, `idleCompaction=false`, `model="opus[1m]"`, `env.CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH="5"`,
`env.CLAUDE_CODE_RETRY_WATCHDOG="1"`. 기존 파일의 다른 key와 `permissions`·`env`의 다른 하위 key는 보존해야 한다(MUST). 재실행은
idempotent해야 한다(MUST).

#### Scenario: settings 파일 부재

- **WHEN** `.claude/settings.json`이 없는 repo에서 init을 실행하면
- **THEN** 전제조건 key 전부(`env.CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` 포함)를 담은 파일이 생성되고, `permissions.defaultMode`는 없다

#### Scenario: 기존 settings 보존

- **WHEN** 무관한 key(`statusLine` 등)·`permissions.allow`·기존 `env` 항목을 가진 settings가 이미 있으면
- **THEN** 무관한 key·`permissions.allow`·기존 `env` 항목은 그대로 남고 전제조건 key(신규 `env.CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` 포함)만 설정된다

#### Scenario: 재실행 수렴

- **WHEN** init을 두 번 실행하면
- **THEN** 두 번째 실행 후 파일 내용이 첫 실행 결과와 동일하다

#### Scenario: thinking은 쓰지 않는다

- **WHEN** `alwaysThinkingEnabled`를 정한 settings에서, 또는 정하지 않은 settings에서 init을 실행하면
- **THEN** 그 key는 실행 전과 같다

#### Scenario: 오래 쉰 session

- **WHEN** init이 수렴한 repo의 session이 20만 token을 넘긴 채 한 시간을 쉬면
- **THEN** 그 context는 compact되지 않는다

#### Scenario: 한도에 닿은 turn

- **WHEN** 그런 session의 turn이 usage limit에 닿으면
- **THEN** turn은 메뉴로 끝나지 않고 풀릴 때까지 기다린다

## REMOVED Requirements

### Requirement: Settings 전제조건의 merge-write

**Reason**: idle compaction을 운영자의 것으로 두던 결정이 뒤집혔다 — "Init은 전제조건을 settings에 합쳐 쓴다"로 다시 세웠다.
**Migration**: init을 다시 돌린다.
