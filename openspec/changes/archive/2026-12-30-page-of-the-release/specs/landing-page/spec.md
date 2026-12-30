## MODIFIED Requirements

### Requirement: Site 서사의 내용

사이트의 default page(`/`)는 English 단일 서사여야 하며(SHALL) 다음을 실어야 한다(SHALL): 기억 system 시각화(작업기억 → 응고 gate → 장기기억 → 재접지
주기), 정지를 막고 anchor로 돌려보내는 기제를 보여주는 show-don't-tell 표현, plugin 3종(ploop·tx·refine) 각각의 소개, 이 kit이
제 안에서 개발된다는 자기개발(재귀적 자기개선) 표기. 꺼진 채 실리는 plugin(principles)은 켜야 온다는 사실과 함께 한 줄로 싣는다(SHALL).
version-up는 다루지 않는다(MUST NOT) — 모든 plugin에 딸려 와 고를 것이 없고, 할 일이 생기면 session 시작의 알림이 제 command를 말한다. 기억 시각화는 hero의 서술 산문에 선행해야 한다(MUST). 반응형이어야 한다(MUST).

#### Scenario: 그래픽 우선

- **WHEN** page가 열리면
- **THEN** 기억 시각화가 문서 순서상 hero 서술 산문보다 앞에 있다

#### Scenario: 자기개발 표기

- **WHEN** 방문자가 page를 끝까지 읽으면
- **THEN** 이 kit이 제 안에서 개발된다는 사실이 적혀 있다

#### Scenario: 꺼진 채 실리는 plugin

- **WHEN** 방문자가 module 절을 읽으면
- **THEN** principles가 무엇이고 청하기 전에는 꺼져 있다는 것을 안다

## ADDED Requirements

### Requirement: PyPI page는 README와 함께 움직인다

README.md의 변경은 root package의 새 version과 동반이 CI로 강제되어야 한다(MUST) — PyPI의 page는 그 README이고, 새 version만이 그것을
옮긴다.

#### Scenario: version 없이 고친 README

- **WHEN** README.md를 고치고 `pyproject.toml`을 그대로 둔 PR이 열리면
- **THEN** CI가 실패해 PyPI에 옛 글이 남기 전에 차단한다
