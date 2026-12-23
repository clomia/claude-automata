# checkout-plugins Specification

## Purpose

claude-automata를 채택한 repository의 checkout이 — 새 machine의 새 clone까지 — 첫 session부터 제 plugin을 갖추는 일. repository의 settings는 plugin을 켤 뿐 설치하지 않으므로, 갖추는 일은 그 settings가 싣는 session 시작의 hook이 한다.

## Requirements

### Requirement: 첫 session이 빠진 plugin을 갖춘다

채택한 repository의 checkout에서 session이 시작되면(startup·resume), 그 settings의 hook은 settings가 켰으나 이 checkout에
설치되지 않은 kit의 plugin을 project scope로 설치해야 한다(SHALL). machine이 marketplace를 모르면 먼저 등록한다. 사람에게
묻거나 시키지 않는다. 이미 닿는 plugin — user scope의 것, 같은 repository의 다른 worktree가 설치한 것 — 은 설치하지
않아야 한다(MUST NOT).

#### Scenario: 새 machine의 새 clone

- **WHEN** marketplace도 plugin도 없는 machine에서 채택한 repository의 새 clone을 열고 folder를 신뢰하면
- **THEN** 그 session에 kit의 plugin이 모두 실리고, 설치 오류가 없으며, 첫 prompt가 그 skill과 hook을 갖고 나간다

#### Scenario: 무인 실행

- **WHEN** 남는 machine의 새 clone에서 `claude -p`를 돌리면
- **THEN** 그 실행에 kit의 plugin이 실린다

#### Scenario: 이미 갖춘 checkout

- **WHEN** 켜진 plugin이 모두 닿는 checkout에서 session이 시작되면
- **THEN** 설치 명령은 한 번도 돌지 않고 출력이 없다

#### Scenario: 설치할 수 없다

- **WHEN** marketplace를 받을 수 없거나 한 plugin의 설치가 실패하면
- **THEN** 나머지 plugin의 설치는 시도되고, hook의 실패와 CLI가 말한 이유가 보이며, session은 계속되고, 다음 시작이 다시 시도한다

### Requirement: 갖추는 일은 있는 것을 바꾸지 않는다

그 설치는 machine이 마지막으로 본 catalog의 version으로 해야 한다(SHALL). catalog를 최신화하거나, 이미 있는 설치본을
올리거나, repository의 추적 파일과 사용자 settings를 쓰지 않아야 한다(MUST NOT). 이 settings가 `true`로 켜지 않은 plugin은
설치하지 않아야 한다(MUST NOT).

#### Scenario: machine의 catalog가 발행본보다 뒤다

- **WHEN** marketplace에 더 새 release가 있는 machine에서 새 clone의 첫 session이 시작되면
- **THEN** machine의 catalog가 가리키던 version이 설치되고 catalog는 그대로다

#### Scenario: clone의 tree

- **WHEN** 새 clone의 첫 session이 plugin을 갖추면
- **THEN** `git status`가 깨끗하고 사용자의 settings는 실행 전과 같다

#### Scenario: 꺼 둔 plugin

- **WHEN** repository의 settings가 한 plugin을 `false`로 두었거나, 켜지 않은 plugin을 marketplace가 발행하면
- **THEN** 그 plugin은 설치되지 않고 settings의 값은 그대로다

### Requirement: 매번 새것인 machine은 그대로 둔다

CI와 cloud session에서 그 hook은 아무것도 하지 않아야 한다(MUST NOT): 설치가 실행마다의 비용이 되고, kit 없이 돌던 환경이
소비자 모르게 바뀐다.

#### Scenario: CI의 실행

- **WHEN** `CI`나 `CLAUDE_CODE_REMOTE`가 선 환경에서 session이 시작되면
- **THEN** hook은 `claude`를 한 번도 부르지 않고 성공으로 끝난다
