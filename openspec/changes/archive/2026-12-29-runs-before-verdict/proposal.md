# runs-before-verdict

## Why

`land`는 push하거나 draft를 ready로 바꾼 뒤, 도는 검사가 하나라도 보이면 GitHub가 검사를 다 올렸다고 여겼다. 바깥 App의 검사는 workflow의 run보다
먼저 올라와 1초 만에 끝나기도 한다. 그 사이에 물으면 통과한 App의 검사 하나만 보이고, land는 그것을 모두 통과로 읽어 병합을 청했다(2026-12, 이 repository의
land에서). 필수 검사가 있으면 GitHub가 거절하지만, ruleset을 쓸 수 없는 repository에서는 검사 없이 병합된다. push 뒤에는 기다림 자체가 없었다.

## What Changes

- 기다림을 끝내는 것은 workflow의 run뿐이다. push한 뒤에도 같은 기다림을 둔다.

## Capabilities

### New Capabilities

### Modified Capabilities

- `tx-stack`: 어떤 검사가 판정을 여는가.
