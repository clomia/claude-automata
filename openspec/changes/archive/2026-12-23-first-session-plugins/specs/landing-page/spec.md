# Spec Delta

## MODIFIED Requirements

### Requirement: INSTALL.md의 재시작 술어

init이 기록하는 settings에는 세션 시작에만 읽히는 것(`model`)이 있으므로, installed state는 init 이후의 세션 재시작을 별도 술어로 요구해야
한다(SHALL). 설치 agent가 자기 세션을 재시작하지도 그 context를 재시작 너머로 잇지도 못한다는
사실과, 재시작 및 재개 방법(돌아온 세션이 이 문서를 다시 읽어 마저 수렴하도록 하는 사용자 행동)을 사용자에게 표면화해야 한다는 것을 술어에 담아야 한다(MUST).

#### Scenario: 재시작 관문

- **WHEN** 설치 agent가 init을 실행한 세션에서 곧바로 다음 단계로 나아가려 하면
- **THEN** installed state가 init 이후의 세션 재시작을 요구하고, agent는 스스로 재시작할 수
  없으므로 재시작과 재개 방법(재시작 후 같은 요청을 다시 보내면 돌아온 세션이 이 문서를 다시
  읽어 마저 수렴)을 사용자에게 표면화한다
