## MODIFIED Requirements

### Requirement: External CLI provisioning

`init`은 `gh`, Node.js ≥ 26(`node`·`npm`·`npx` — 가장 새 LTS line이다: kit은 최신에서만 검증하며, tx가 pin한 OpenSpec CLI 자체의 하한은 22.20이다), `repomix`가 PATH에 있는지 검사하고, 없거나
하한 아래인 것은 sudo 없이 사용자 영역에 설치해야 한다(SHALL). 이미 있는 도구는 건너뛰어야 한다(MUST). `openspec`은 설치하지 않는다(MUST NOT) — tx
plugin이 pin된 version을 npx로 fetch하며 pin의 single home은 tx다. `gh` 인증은 자동화하지 않고, 미인증이면 `gh auth login` 안내를 출력해야
한다(SHALL).

#### Scenario: 도구가 이미 있음

- **WHEN** `gh`가 PATH에 있으면
- **THEN** 설치를 건너뛰고 satisfied로 보고한다

#### Scenario: 도구 부재 시 사용자 영역 설치

- **WHEN** `node`가 PATH에 없으면
- **THEN** sudo 없이 사용자 영역에 설치되고 이후 `npx`가 동작한다

#### Scenario: 미지원 platform

- **WHEN** 지원하지 않는 platform(예: Windows)에서 실행하면
- **THEN** 실패한 항목과 수동 설치 안내를 출력하고 나머지 항목은 계속 진행한다

#### Scenario: 하한 아래의 Node

- **WHEN** PATH의 `node`가 26보다 낮으면
- **THEN** 사용자 영역에 새 Node가 설치되고, 보고는 그 설치 경로가 PATH에서 옛 node보다 앞서야 함을 적는다
