# Tasks

## 1. 침묵

- [x] 1.1 `main.py` — 물음의 timer는 turn이 열린 뒤에는 물러난다. 검증: 사람이 연 turn과 그 밖의 turn이 각각 도는 동안의 test가
  0.76.0에서 실패하고 지금 통과한다.
- [x] 1.2 `ARCHITECTURE.md` — 결정 30, 그리고 주간 한도의 한계(결정 19·25의 주장). 검증: "heartbeat의 몫"을 grep으로 훑는다.
- [x] 1.3 version 0.76.1.
- [x] 1.4 실제 Claude Code의 대화형 session(local stub, 30분은 60초로 줄인 사본)에서, 대기가 끝나는 시각을 가로지르는 turn에
  hold가 끼어들지 않고 그 끝에 한 번 온다.
