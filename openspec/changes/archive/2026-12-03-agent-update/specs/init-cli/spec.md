## ADDED Requirements

### Requirement: 설치본의 update

`init`은 최신화한 catalog에 대어, 이 machine의 모든 설치본 — 어느 scope, 어느 repository의 것이든 — 을 발행된
version으로 올려야 한다(SHALL): 뒤처졌거나 load에 실패하는 것을 `claude plugin update <name>@claude-automata
--scope <scope>`로, 그 repository에서. catalog는 machine의 것이어서 최신화 뒤에 남은 설치본은 load에 실패할
수 있다. 사라진 repository의 설치본, managed 설치본, catalog가 발행하지 않는 plugin은 건드리지 않아야
한다(MUST NOT). CLI가 올렸다고 보고한 것만 올린 것이다 — 건너뛴 update는 뒤처진 채다.

#### Scenario: 뒤처진 설치본

- **WHEN** user scope나 어느 repository의 설치본이 발행된 version보다 낮으면
- **THEN** init이 그것을 그 scope에서 올리고 plugins 항목이 옛 version과 새 version을 보고한다

#### Scenario: CLI가 건너뛴 update

- **WHEN** CLI가 update를 올리지 않고 끝내면(다른 session이 그 version folder를 쓰는 중일 때처럼)
- **THEN** 이 repository나 user scope의 설치본이면 plugins 항목이 실패로 보고되고, 다른 repository의 것이면 그
  repository에서 마칠 일로 보고되며 이 repository의 수렴은 이어진다

#### Scenario: 이미 현행인 machine

- **WHEN** 모든 설치본이 발행된 version이고 load에 실패하는 것이 없으면
- **THEN** init은 update를 한 번도 부르지 않는다

#### Scenario: 읽히지 않는 catalog

- **WHEN** 발행된 version을 읽을 수 없으면
- **THEN** init은 어떤 설치본도 현행으로 치지 않고 아는 plugin 전부에 update를 부른다

### Requirement: Claude Code 판정

`init`은 plugin을 건드리기 전에 Claude Code가 plugin이 도는 release 이상인지 보고해야 한다(SHALL). 그보다 낮으면
실패로 보고하고 update를 안내하며, marketplace와 설치본을 그대로 두어야 한다(MUST) — 낮은 Claude Code 아래에서
최신화된 catalog는, 올릴 수 없는 설치본을 load 불가로 남긴다.

#### Scenario: 현행 Claude Code

- **WHEN** Claude Code가 plugin manifest의 `engines`가 말하는 release 이상이면
- **THEN** claude 항목이 satisfied로 보고되고 plugin 수렴이 이어진다

#### Scenario: 낮은 Claude Code

- **WHEN** Claude Code가 그 release보다 낮으면
- **THEN** claude 항목이 실패로 보고되고, init은 catalog를 최신화하지도 설치본을 올리지도 않으며, 수렴을 기록하지 않는다

## MODIFIED Requirements

### Requirement: Plugin cache의 결정론적 수렴

`init`은 settings 선언에 더해 `claude` CLI로 plugin cache를 직접 수렴해야 한다(SHALL): `claude plugin marketplace add
clomia/claude-automata`(idempotent) 후 `claude plugin marketplace update claude-automata`로 listing을 최신화하고,
설치본을 발행된 version으로 올린 뒤(설치본의 update requirement), marketplace manifest의 각 plugin 중 target
repo에 project scope로 미설치인 것을 `claude plugin install <name>@claude-automata --scope project`로 설치한다.
재실행은 idempotent해야 한다(MUST).

#### Scenario: 미설치 repo에서 결정론적 설치

- **WHEN** plugin이 없는 repo에서 claude CLI가 있는 상태로 init이 실행되면
- **THEN** marketplace가 등록·최신화되고 manifest의 전 plugin이 project scope로 cache에 설치되며, 설치된 목록이 보고된다

#### Scenario: 부분 실패는 계속 진행한다

- **WHEN** 일부 plugin의 install이 실패하면
- **THEN** 나머지 plugin 설치는 계속되고 실패 항목과 사유가 보고되며 init은 비정상 종료 code를 반환한다

### Requirement: 설치 판별의 oracle

설치와 version의 판별은 `claude plugin list --json`을, 발행된 version은 CLI가 최신화한 catalog(`claude plugin
marketplace list --json`의 `installLocation`)를 oracle로 해야 한다(MUST) — CLI 출력 산문을 파싱하지 않는다.
update의 결과는 `--json`의 한 줄과 exit code로 읽는다.

#### Scenario: 기설치 repo의 재실행

- **WHEN** 전 plugin이 이미 project scope로 설치된 repo에서 init이 재실행되면
- **THEN** 설치 시도 없이 satisfied로 보고된다
