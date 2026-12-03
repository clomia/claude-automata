## ADDED Requirements

### Requirement: Dialog에는 기다리지 않고 답한다

무인 session에서 plugin은 hook이 받는 dialog에 사람을 기다리지 않도록 답해야 한다(SHALL): permission 요청(critical-path 삭제·ask
rule·`AskUserQuestion`·plan 승인 등 hook이 받는 전부)은 **deny**하고(MUST), plan mode 진입은 **진입 전에 deny**하며(MUST) — 진입은 승인
없이 통과하지만 이탈(plan 승인)은 사람만 풀 수 있어, 진입하면 session이 plan mode에 갇힌다 — MCP elicitation은 **decline**한다(MUST). plugin은
어떤 요청도 allow해서는 안 된다(MUST NOT) — 무인 계약은 승인을 대신하지 않고 기다림만 없앤다.

#### Scenario: critical-path 삭제

- **WHEN** 무인 session이 bypass 모드에서 `rmdir /some-top-level-dir`를 시도하면
- **THEN** countdown dialog 없이 즉시 거부되고, 에이전트는 정확한 절대 경로 규칙을 담은 사유를
  받는다

#### Scenario: plan mode

- **WHEN** 무인 session의 main이 `EnterPlanMode`를 호출하면
- **THEN** 호출이 거부되고 session의 permission mode는 그대로다

### Requirement: Deny 사유는 행동을 바꾼다

permission 요청을 deny하는 사유는 에이전트가 행동을 바꿀 수 있어야 한다(MUST) — 질문이면 스스로 결정하고 가정을 밝혀 계속하라, 그 밖이면 같은 형태로 재시도하지 말고 승인이
필요 없게 고치거나 미완으로 남기되 이유를 기록하고 계속하라, 삭제라면 정확한 절대 경로를 쓰라. 두 plugin은 같은 요청에 같은 답을 낸다(SHALL).

#### Scenario: 질문

- **WHEN** 무인 session의 main이 `AskUserQuestion`을 호출하면
- **THEN** 질문 창이 뜨지 않고, 에이전트는 스스로 결정해 가정을 밝히고 계속하라는 사유를 받는다

## REMOVED Requirements

### Requirement: Dialog answers

**Reason**: one requirement stated several behaviors in more text than a requirement may hold.
**Migration**: its statements and every scenario continue, unchanged in meaning, in "Dialog에는 기다리지 않고 답한다", "Deny 사유는 행동을 바꾼다".
