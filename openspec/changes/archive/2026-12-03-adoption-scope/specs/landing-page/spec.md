## MODIFIED Requirements

### Requirement: INSTALL.md는 update의 수렴 대상이다

`INSTALL.md`가 서술하는 installed state는 update가 다시 수렴하는 상태이기도 해야 한다(SHALL): 문서는 plugin이
바뀌었거나 load에 실패할 때 다시 읽히는 것임을 밝히고, 설치된 plugin이 marketplace가 발행한 version이라는
술어 — init이 그렇게 만든다 — 를 포함해야 한다(MUST). 그 수렴이 채택한 repository의 것임과, plugin이 machine의
scope로만 닿는 자리에서는 `update`가 machine만 올린다는 것도 밝혀야 한다(MUST).

#### Scenario: update 뒤의 재독

- **WHEN** plugin이 바뀐 뒤 agent가 `INSTALL.md`를 다시 읽으면
- **THEN** 이미 참인 술어는 그대로 두고, 참이 아닌 것만 다시 참으로 만든다

#### Scenario: 채택하지 않은 repository에서의 재독

- **WHEN** settings가 kit의 plugin을 켜지 않은 repository의 agent가 update를 하려고 이 문서를 읽으면
- **THEN** 문서는 그 repository를 설치 상태로 만들라고 하지 않고 `update`를 가리킨다
