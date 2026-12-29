# runs-before-verdict — design

- workflow가 하나도 돌지 않는 repository에서는 전과 같이 30초의 상한이 기다림을 끝낸다.
- 기각: ruleset의 필수 검사 이름을 읽어 기다리기 — 틈이 위험한 곳이 바로 ruleset이 없는 repository다.
