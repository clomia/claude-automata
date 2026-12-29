# works-before-published

## Why

`main`에 land하는 것이 곧 배포인데, 배포가 진짜 Claude Code에서 도는지는 아무도 보지 않았다. 새 설정을 요구하게 된 배포는 update만 한 설치에서
arm되지 않는다.

덜어 낼 것도 있다. commit guard는 commit의 directory를 알 수 없으면 막았는데, `cd /path && git commit`처럼 명령에 그대로 적힌 것까지 모른다고
했다. 의심뿐인 거절은 매번 요청 하나를 쓴다. anchor를 file에 두는 사람도 launch에는 본문을 붙여 넣어야 했다. tx의 검사 표시는 squash commit에
남았고, 손으로 자른 branch는 land할 수 없었다.

## What Changes

- 병합 전에 진짜 session이 그 배포를 받아 arm하고, 일하고, 쉬고, 깨어나고, 끝난다 — kit이 도는 가장 오래된 Claude Code와 최신에서.
- `/ploop:launch <file>`: file이 anchor다. launch마다 다시 읽고, 바뀌었으면 armed인 loop를 이어받는다. armed임을 말하는 표시를 문서로 약속한다.
- commit guard는 적혀 있는 `cd`를 따라가고, 알 수 없는 것에는 말하지 않는다.
- `land`는 base가 아닌 어떤 branch든 land한다. 검사 표시는 병합 전에 본문을 떠난다.

## Capabilities

### New Capabilities

- `ploop-launch`: launch가 anchor를 받는 길과 armed의 표시.

### Modified Capabilities

- `tx-stack`: guard가 말하는 때, land하는 branch, 표시의 끝.
- `update-convergence`: 배포의 조건.
