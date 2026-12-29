# Tasks

## 1. 기억의 자리

- [x] 1.1 `memory:` — 읽기, 주소의 한 해석, 모든 배달. 검증: 이름 지은 loop와 짓지 않은 loop의 배달을 도는 test.
- [x] 1.2 본문 — launch와 compaction 뒤(`remember`). 검증: 온전한 것, 잘린 것, 무음이어야 할 넷의 test.
- [x] 1.3 relaunch가 대기열을 지킨다. 검증: 종전 계약을 뒤집은 test.
- [x] 1.4 `ARCHITECTURE.md`·`MEMORY.md`·skill 둘. 검증: "launch가 비운다"를 grep으로 훑는다.
- [x] 1.5 version 0.79.0.

## 2. 통합 확인

- [x] 2.1 실제 Claude Code의 대화형 session(답은 local stub API)에서 launch와 compaction 뒤에 본문이 한 번씩 놓이고, 긴 본문이 한도 안에
  잘려 놓인다.
- [x] 2.2 `memory:` 없는 세 종류의 loop에서 hook의 출력과 state file이 0.78.0과 같다.
