# Spec Delta

## ADDED Requirements

### Requirement: 갖추는 hook의 merge-write

`init`은 target repo의 settings에 빠진 plugin을 갖추는 `SessionStart` hook(checkout-plugins)을 두어야 한다(SHALL). `init`이
소유하는 것은 그 handler 하나다: host의 다른 hook은 — 같은 event, 같은 group에 있어도 — 보존해야 한다(MUST). 이전 init이 쓴
다른 형태의 것은 지금의 것으로 교체하고, 재실행은 idempotent해야 한다(MUST).

#### Scenario: hook이 없는 repository

- **WHEN** hook이 없는, 또는 host의 hook만 있는 settings에서 init을 실행하면
- **THEN** 그 hook이 하나 생기고 host의 hook은 전부 그대로다

#### Scenario: 이전 형태의 hook

- **WHEN** 이전 init이 쓴 형태의 hook이 host의 handler와 같은 group에 있는 settings에서 init을 실행하면
- **THEN** 옛 형태는 사라지고 지금의 hook이 하나 서며, host의 handler는 제 group에 남는다

## MODIFIED Requirements

### Requirement: machine의 수렴 기록

`init`과 `update`는 machine의 수렴이 failed도 deferred도 없이 끝났을 때 그 machine이 수렴한 것을
`~/.local/share/claude-automata/converged.json`에 기록해야 한다(SHALL): catalog가 발행하는 plugin version들과,
init이 settings에 쓰는 내용을 data로 — (key의 경로, 값)의 목록, init이 걷는 값의 목록, init이 두는 hook. 기록은 checkout을
가리키지 않는다. 그 밖의 끝에서는, 그리고 발행된 version을 읽지 못했을 때는 기록을 바꾸지 않아야 한다(MUST
NOT). init이 settings에 쓰는 내용의 home은 하나여야 한다(MUST): merge와 기록이 같은 목록에서 나온다.

#### Scenario: 수렴한 실행

- **WHEN** init이나 update의 모든 항목이 satisfied로 끝나면
- **THEN** 기록이 발행된 version들과 init이 쓰는 내용을 담는다

#### Scenario: 수렴하지 못한 실행

- **WHEN** 한 항목이라도 failed이거나 plugin 설치가 deferred이면
- **THEN** 기록은 실행 전과 같다

#### Scenario: repository 밖의 update

- **WHEN** git repository가 아닌 directory에서 update가 수렴하면
- **THEN** 기록이 생긴다

#### Scenario: plugin의 판정과 같다

- **WHEN** plugin이 그 기록으로 어떤 settings를 판정하면
- **THEN** 그 판정은 init이 그 settings를 그대로 둘 때, 그리고 그때만 "수렴"이다
