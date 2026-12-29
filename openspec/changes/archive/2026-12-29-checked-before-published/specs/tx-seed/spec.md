## ADDED Requirements

### Requirement: 비공개 repository는 같은 검사를 두 번 사지 않는다

심는 workflow의 두 job은 비공개 repository에서, 본문이 tx의 검사를 말하는 pull request에 대해 건너뛰어져야 한다(SHALL) — GitHub는 건너뛴 job을
성공으로 보고하므로 필수 검사는 채워진다. 그 밖의 pull request와 공개 repository에서는 두 job이 돌아야 한다(SHALL).

#### Scenario: tx가 닫은 비공개 pull request

- **WHEN** 비공개 repository에서 tx가 검사하고 연 pull request의 event가 오면
- **THEN** 두 job은 runner를 쓰지 않고 성공으로 보고된다

#### Scenario: tx를 지나지 않은 pull request

- **WHEN** 비공개 repository에서 본문에 그 말이 없는 pull request가 열리면
- **THEN** 두 job이 돈다
