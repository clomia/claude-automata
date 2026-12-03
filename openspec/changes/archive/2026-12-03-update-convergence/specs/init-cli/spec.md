## ADDED Requirements

### Requirement: 수렴 기록

`init`은 모든 항목이 satisfied로 끝났을 때 — failed도 deferred도 없을 때 — 이 machine에서 이 repository를 수렴한
시각을 `~/.local/share/claude-automata/converged.json`에 repository root별로 기록해야 한다(SHALL). 그 밖의
끝에서는 기록을 바꾸지 않아야 한다(MUST NOT). plugin은 이 기록을 자신의 마지막 변경 시각에 대어 뒤처진
repository를 알린다(update-convergence).

#### Scenario: 수렴한 실행

- **WHEN** init의 모든 항목이 satisfied로 끝나면
- **THEN** 그 repository root의 기록이 지금 시각이 된다

#### Scenario: 수렴하지 못한 실행

- **WHEN** 한 항목이라도 failed이거나 plugin 설치가 deferred이면
- **THEN** 기록은 실행 전과 같다

### Requirement: 발행이 끝난 plugin의 회수

`init`은 발행이 끝난 plugin — 이름이 바뀌었거나 거둬져 init이 이름으로 아는 것 — 을 거둬야 한다(SHALL): machine
전역(user scope)의 설치본과 이 repository에 묶인 설치본을 uninstall하고, settings의 `enabledPlugins`에서 그
key를 지운다. 다른 repository에 묶인 설치본과 init이 모르는 plugin은 건드리지 않아야 한다(MUST NOT) — 발행이
끝난 plugin은 설치된 채 매 session에서 load에 실패하고, 낡은 init은 새 plugin을 그것으로 오인해서는 안 된다.

#### Scenario: 이름이 바뀐 plugin

- **WHEN** 옛 이름의 설치본이 user scope나 이 repository에 남은 machine에서 init이 실행되면
- **THEN** 그 설치본이 uninstall되고 plugins 항목이 그것을 retired로 보고한다

#### Scenario: 다른 repository의 설치본

- **WHEN** 옛 이름의 설치본이 다른 repository에 묶여 있으면
- **THEN** init은 그것을 건드리지 않는다

#### Scenario: settings의 옛 key

- **WHEN** settings의 `enabledPlugins`에 발행이 끝난 plugin의 key가 있으면
- **THEN** init 뒤 그 key는 없다

#### Scenario: init이 모르는 plugin

- **WHEN** 이 marketplace의 plugin 가운데 init이 발행 중으로도 발행이 끝난 것으로도 알지 못하는 것이 설치돼 있으면
- **THEN** init은 그 설치본과 그 key를 그대로 둔다

### Requirement: Python 판정

`init`은 plugin의 hook runner가 uv에게서 받는 interpreter가 final release가 되게 해야 한다(SHALL): pre-release면
final release의 설치를 시도하고, 그래도 pre-release면 실패로 보고하며 uv의 update를 안내해야 한다(SHALL) —
kit의 Python 하한을 pre-release로만 아는 uv가 설치한 pre-release는 final이 곁에 설치될 때까지 uv의 선택으로
남고, 그 설치는 현행 uv만 할 수 있다.

#### Scenario: final release

- **WHEN** runner가 받는 interpreter가 final release면
- **THEN** python 항목이 그 version과 함께 satisfied로 보고된다

#### Scenario: 낡은 uv가 남긴 pre-release

- **WHEN** runner가 받는 interpreter가 pre-release이고 uv가 final release를 설치할 수 있으면
- **THEN** init이 그것을 설치하고 python 항목이 satisfied로 보고된다

#### Scenario: uv 자체가 낡음

- **WHEN** 설치를 시도한 뒤에도 runner가 받는 interpreter가 pre-release면
- **THEN** python 항목이 실패로 보고되고 note가 `uv self update` 뒤의 재실행을 안내한다

## MODIFIED Requirements

### Requirement: Marketplace and plugin registration
`init`은 `extraKnownMarketplaces`에 claude-automata marketplace를 map 형식(`{"claude-automata": {"source": {"source": "github", "repo": "clomia/claude-automata"}}}`)으로 등록하고, marketplace manifest(`.claude-plugin/marketplace.json`)에 열거된 모든 plugin을 `enabledPlugins`에 `"<plugin>@claude-automata": true` key로 활성화해야 한다(SHALL). plugin 목록의 single home은 marketplace.json이며, CLI는 package에 동봉된 사본을 읽어야 한다(MUST) — 목록을 코드에 중복하지 않는다.

#### Scenario: 등록 완료
- **WHEN** init이 완료되면
- **THEN** settings에 marketplace 항목과 manifest의 모든 plugin(`ploop`·`refine`·`tx`·`version-up`)의 enabled key가 존재한다
