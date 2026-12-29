## MODIFIED Requirements

### Requirement: Stall record

ploop 무인 session에서 plugin이 답하지 못한 dialog가 사람을 기다리기 시작하면 — 권한 prompt·
elicitation이 약 6초 대기했거나, usage-limit 자동 재개가 사람을 기다리거나 포기하면 — ploop은
그 사실(종류·harness message·시각)을 loop.log에 `Stall` entry로 남겨야 한다(SHALL). 기록은
대기를 풀지 않으며, 사후 판독(docent)의 증거다.

#### Scenario: 답하지 못한 prompt

- **WHEN** 무인 loop session에서 sandbox network 요청 prompt가 6초 넘게 대기하면
- **THEN** loop.log에 `[[ Stall - <시각> ]]` entry가 그 종류와 message로 추가된다
