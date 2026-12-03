## MODIFIED Requirements

### Requirement: 수렴 기록

`init`은 모든 항목이 satisfied로 끝났을 때 — failed도 deferred도 없을 때 — 이 repository가 수렴한 plugin
version들을 `~/.local/share/claude-automata/converged.json`에 기록해야 한다(SHALL). key는 repository의 main
working tree(없으면 git directory)여서 linked worktree가 같은 기록을 쓴다. 그 밖의 끝에서는, 그리고 발행된
version을 읽지 못했을 때는 기록을 바꾸지 않아야 한다(MUST NOT). plugin은 session이 도는 version을 이 기록에
대어 뒤처진 repository를 알린다(update-convergence).

#### Scenario: 수렴한 실행

- **WHEN** init의 모든 항목이 satisfied로 끝나면
- **THEN** 그 repository의 기록이 catalog가 발행하는 version들이 된다

#### Scenario: 수렴하지 못한 실행

- **WHEN** 한 항목이라도 failed이거나 plugin 설치가 deferred이면
- **THEN** 기록은 실행 전과 같다

#### Scenario: linked worktree에서의 실행

- **WHEN** linked worktree에서 init이 수렴하면
- **THEN** 기록의 key는 그 repository의 main working tree다

## ADDED Requirements

### Requirement: machine만의 update

`claude-automata update`는 machine의 것만 수렴해야 한다(SHALL): 도구, Claude Code 판정, machine의 모든
설치본의 update, user scope에 남은 발행이 끝난 plugin의 회수. repository를 읽거나 쓰지 않아야 한다(MUST NOT) —
settings를 쓰지 않고, plugin을 project scope로 설치하지 않고, 수렴을 기록하지 않는다. git repository 밖에서도
돌아야 한다(MUST). 출력과 exit code는 init의 같은 항목들과 같다.

#### Scenario: 채택하지 않은 repository에서

- **WHEN** settings가 kit의 plugin을 켜지 않은 repository에서 update를 실행하면
- **THEN** 그 repository에는 아무것도 생기지 않고, machine의 설치본은 발행된 version이 된다

#### Scenario: repository 밖에서

- **WHEN** git repository가 아닌 directory에서 update를 실행하면
- **THEN** 오류 없이 같은 일을 한다
