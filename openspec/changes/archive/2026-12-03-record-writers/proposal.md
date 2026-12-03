# record-writers

## Why

`update`가 관측한 수렴을 기록하게 된 뒤(observed-convergence), update-convergence의 한 문장이 기록의 writer를
여전히 `init` 하나로 적고 있다. session 시작의 판정은 누가 썼는지를 가리지 않는다 — 문장이 그렇게 말해야 한다.

## What Changes

- "A session behind is told at its start": 기록을 writer 없이 가리키고, `update`가 남긴 기록의 scenario를 둔다.
  구현은 그대로다.

## Capabilities

### New Capabilities

(없음)

### Modified Capabilities

- `update-convergence`: 기록을 가리키는 문장.

## Impact

- `openspec/specs/update-convergence/spec.md`뿐이다. 코드와 version은 그대로다.
