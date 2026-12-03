## ADDED Requirements

### Requirement: INSTALL.md는 update의 수렴 대상이다

`INSTALL.md`가 서술하는 installed state는 update가 다시 수렴하는 상태이기도 해야 한다(SHALL): 문서는 plugin이
바뀐 뒤 다시 읽히는 것임을 밝히고, 설치된 plugin이 marketplace가 발행한 version이라는 술어 — 그 교체는 사람의
행위다 — 를 포함해야 한다(MUST).

#### Scenario: update 뒤의 재독

- **WHEN** plugin이 바뀐 뒤 agent가 `INSTALL.md`를 다시 읽으면
- **THEN** 이미 참인 술어는 그대로 두고, 참이 아닌 것만 다시 참으로 만든다

## MODIFIED Requirements

### Requirement: Site 서사의 내용

사이트의 default page(`/`)는 English 단일 서사여야 하며(SHALL) 다음을 실어야 한다(SHALL): 기억 system 시각화(작업기억 → 응고 gate → 장기기억 → 재접지
주기), advisor의 정지-차단·재소집 기제를 보여주는 show-don't-tell 표현, plugin 3종(ploop·tx·refine) 각각의 소개, 모든 기여가 이 환경을 돌리는
Claude Code agent에 의해 작성된다는 자기개발(재귀적 자기개선) 표기. version-up는 기억 이론 밖의 add-on이므로 방문자 표면에서 다루지 않는다(MUST
NOT). 기억 시각화는 hero의 서술 산문에 선행해야 한다(MUST). 반응형이어야 한다(MUST).

#### Scenario: 그래픽 우선

- **WHEN** page가 열리면
- **THEN** 기억 시각화가 문서 순서상 hero 서술 산문보다 앞에 있다

#### Scenario: 자기개발 표기

- **WHEN** 방문자가 page를 끝까지 읽으면
- **THEN** 모든 기여가 Claude Code agent 작성이라는 사실이 명시되어 있다

### Requirement: Site의 자체 완결

사이트의 이해는 자체 완결이어야 한다(MUST) — page를 떠나지 않고 스크롤만으로 정체·기제·가치·시작법이 전달되며, module 소개는 정본 link를 두지 않는다(MUST NOT —
page의 repo link들은 전부 repo root와 INSTALL.md 두 곳으로만 수렴한다). 정본 본문을 복제해서는 안 된다(MUST NOT) — 자체 완결은 이해의 완결이지 정본 전문의
이식이 아니다. 한국어 변형이 `/ko/` 경로에 존재해야 하며(SHALL — default는 English, 언어 toggle 상호 연결, 한국어 기반 + native 영어 어휘), link 결속
검증의 표면에 포함되어야 한다(MUST).

#### Scenario: 자체 완결 이해

- **WHEN** 방문자가 외부 link를 하나도 열지 않고 page를 끝까지 스크롤하면
- **THEN** 무엇인지·advisor 기제·기억 구조·시작법이 전부 전달되고, module 절에 정본
  link가 없으며, version-up가 등장하지 않는다

#### Scenario: 한국어 page

- **WHEN** 방문자가 `/ko/` 경로에 접속하거나 언어 toggle로 KO를 선택하면
- **THEN** 같은 구조의 한국어 기반 page가 표시되고, default 경로(`/`)는 English로
  유지되며, 두 page가 hreflang으로 상호 선언된다
