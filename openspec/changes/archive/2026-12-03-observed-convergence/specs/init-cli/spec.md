## MODIFIED Requirements

### Requirement: Marketplace and plugin registration
`init`은 `extraKnownMarketplaces`에 claude-automata marketplace를 map 형식(`{"claude-automata": {"source": {"source": "github", "repo": "clomia/claude-automata"}}}`)으로 등록하되 그 entry의 `source`만 쓰고 다른 key는 보존하며, marketplace manifest(`.claude-plugin/marketplace.json`)에 열거된 모든 plugin을 `enabledPlugins`에 `"<plugin>@claude-automata": true` key로 활성화해야 한다(SHALL). plugin 목록의 single home은 marketplace.json이며, CLI는 package에 동봉된 사본을 읽어야 한다(MUST) — 목록을 코드에 중복하지 않는다.

#### Scenario: 등록 완료
- **WHEN** init이 완료되면
- **THEN** settings에 marketplace 항목과 manifest의 모든 plugin(`ploop`·`refine`·`tx`·`version-up`)의 enabled key가 존재한다

#### Scenario: host가 entry에 둔 key

- **WHEN** settings의 claude-automata marketplace entry에 `source` 말고 다른 key(`autoUpdate` 등)가 있으면
- **THEN** init 뒤 그 key는 그대로이고 `source`는 init의 값이다

### Requirement: machine만의 update

`claude-automata update`는 machine의 것만 수렴해야 한다(SHALL): 도구, Claude Code 판정, machine의 모든
설치본의 update. repository에 쓰지 않아야 한다(MUST NOT) — settings를 쓰지 않고, plugin을 project scope로
설치하지 않는다. git repository 밖에서도 돌아야 한다(MUST). 출력과 exit code는 init의 같은 항목들과 같다.

#### Scenario: 채택하지 않은 repository에서

- **WHEN** settings가 kit의 plugin을 켜지 않은 repository에서 update를 실행하면
- **THEN** 그 repository에는 아무것도 생기지 않고, machine의 설치본은 발행된 version이 된다

#### Scenario: repository 밖에서

- **WHEN** git repository가 아닌 directory에서 update를 실행하면
- **THEN** 오류 없이 같은 일을 한다

## ADDED Requirements

### Requirement: update는 관측한 수렴을 기록한다

`update`가 repository 안에서 실행되고 machine의 수렴이 failed도 deferred도 없이 끝났을 때, init이 그 repository에서
바꿀 것이 없으면 — `.claude/settings.json`이 init이 쓸 내용과 이미 같으면 — init과 같은 key와 내용으로 그
수렴을 기록해야 한다(SHALL). 파일은 읽을 뿐이다. 같지 않으면 기록하지 않아야 하며(MUST NOT), kit을 채택한
repository에는 init이 수렴한다는 한 줄을 내야 한다(SHALL).

#### Scenario: 제 pull request로 수렴한 checkout

- **WHEN** init이 쓸 내용을 이미 담은 repository에서, init을 돌린 적 없는 machine이 update를 실행하면
- **THEN** 그 repository의 기록이 생기고 checkout의 어떤 파일도 바뀌지 않는다

#### Scenario: 아직 따라오지 않은 repository

- **WHEN** kit을 채택했으나 settings가 init이 쓸 내용과 다른 repository에서 update를 실행하면
- **THEN** 기록은 그대로이고, 출력의 한 줄이 init을 가리킨다

#### Scenario: 채택하지 않은 repository

- **WHEN** settings가 kit의 plugin을 켜지 않은 repository에서 update를 실행하면
- **THEN** 기록도 그 줄도 없다

#### Scenario: 그 repository의 설치본이 올라가지 않았다

- **WHEN** update가 실행된 repository에 묶인 설치본의 update를 CLI가 건너뛰면
- **THEN** plugins 항목이 실패로 보고되고 기록은 생기지 않는다
