# page-of-the-release

## Why

방문자의 글이 released version과 어긋났다. site는 loop가 정지마다 anchor에 댄다고 말하지만 기다림만 남은 loop는 쉰다. 쉼과 깨어남, 이름 지은 기억,
`principles`는 없었고, 설치에 GitHub repository가 필요하다는 말도 없었다. PyPI의 page는 사라진 advisor를 아직 소개했다: 거기 실리는 README는 새
version으로만 옮겨지는데 version 없이 고쳤기 때문이다.

## What Changes

- site: "끝났다"는 말마다 anchor에 댄다. 쉼과 깨어남, 새 session으로 이어지는 기억, 꺼진 채 실리는 `principles`를 말한다. 휴대폰에서 설치 지시가 잘리지 않는다.
- site와 README의 요건에 GitHub repository가 든다.
- marketplace의 소개가 다른 곳과 같은 말을 한다.
- README가 바뀌면 version도 바뀐다: CI가 묶는다. claude-automata 0.18.2.

## Capabilities

### New Capabilities

### Modified Capabilities

- `landing-page`: `principles`의 자리, version-up를 싣지 않는 까닭, README와 PyPI의 결속.
