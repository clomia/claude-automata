## ADDED Requirements

### Requirement: INSTALL.md는 CI gate를 사용자의 결정으로 둔다

`INSTALL.md`는 비용이 드는 CI job에 tx의 gate를 둘지를 repository 사용자가 내리는 결정으로 술어에 포함해야
한다(MUST): gate가 무엇을 바꾸는지 — gate된 job은 series가 land할 때 top에서 한 번 돌고, light로 선언된
변경에서는 돌지 않는다 — 와 그 정의의 자리를 밝힌다. agent가 묻지 않고 gate를 달거나 빼는 것을 허용해서는
안 된다(MUST NOT).

#### Scenario: 무거운 CI를 가진 repository의 설치나 update

- **WHEN** agent가 그 repository에서 `INSTALL.md`의 술어를 성립시키면
- **THEN** 어느 job에 gate를 둘지 사용자에게 묻고, workflow는 그 답을 싣는다
