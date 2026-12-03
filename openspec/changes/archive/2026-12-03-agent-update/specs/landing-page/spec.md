## MODIFIED Requirements

### Requirement: INSTALL.md는 update의 수렴 대상이다

`INSTALL.md`가 서술하는 installed state는 update가 다시 수렴하는 상태이기도 해야 한다(SHALL): 문서는 plugin이
바뀌었거나 load에 실패할 때 다시 읽히는 것임을 밝히고, 설치된 plugin이 marketplace가 발행한 version이라는
술어 — init이 그렇게 만든다 — 를 포함해야 한다(MUST).

#### Scenario: update 뒤의 재독

- **WHEN** plugin이 바뀐 뒤 agent가 `INSTALL.md`를 다시 읽으면
- **THEN** 이미 참인 술어는 그대로 두고, 참이 아닌 것만 다시 참으로 만든다
