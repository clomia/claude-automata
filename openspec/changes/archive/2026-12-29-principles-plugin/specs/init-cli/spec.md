## MODIFIED Requirements

### Requirement: Marketplace and plugin registration
`init`은 `extraKnownMarketplaces`에 claude-automata marketplace를 map 형식(`{"claude-automata": {"source": {"source": "github", "repo": "clomia/claude-automata"}}}`)으로 등록하되 그 entry의 `source`만 쓰고 다른 key는 보존하며, marketplace manifest(`.claude-plugin/marketplace.json`)의 plugin 가운데 꺼 둔 것(`defaultEnabled: false`)을 뺀 모두를 `enabledPlugins`에 `"<plugin>@claude-automata": true` key로 활성화해야 한다(SHALL). plugin 목록의 single home은 marketplace.json이며, CLI는 package에 동봉된 사본을 읽어야 한다(MUST) — 목록을 코드에 중복하지 않는다.

#### Scenario: 등록 완료
- **WHEN** init이 완료되면
- **THEN** settings에 marketplace 항목과 `ploop`·`refine`·`tx`·`version-up`의 enabled key가 존재하고, 꺼 둔 `principles`의 key는 없다

#### Scenario: repository가 켠 plugin

- **WHEN** settings가 `principles@claude-automata`를 `true`로 두고 있으면
- **THEN** init 뒤에도 그 값은 그대로다

#### Scenario: host가 entry에 둔 key

- **WHEN** settings의 claude-automata marketplace entry에 `source` 말고 다른 key(`autoUpdate` 등)가 있으면
- **THEN** init 뒤 그 key는 그대로이고 `source`는 init의 값이다
