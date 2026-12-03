## REMOVED Requirements

### Requirement: 수렴 기록

**Reason**: the record was kept per repository path; a fresh clone of a converged repository had none.
**Migration**: "machine의 수렴 기록" — one record per machine, written by init and update, carrying what init writes as data.

### Requirement: update는 관측한 수렴을 기록한다

**Reason**: update wrote a per-repository record only where it observed the repository converged; the record is now the machine's and is written wherever update converges it.
**Migration**: "machine의 수렴 기록" for the record, "update는 선 repository를 말한다" for the lines.

## ADDED Requirements

### Requirement: machine의 수렴 기록

`init`과 `update`는 machine의 수렴이 failed도 deferred도 없이 끝났을 때 그 machine이 수렴한 것을
`~/.local/share/claude-automata/converged.json`에 기록해야 한다(SHALL): catalog가 발행하는 plugin version들과,
init이 settings에 쓰는 내용을 data로 — (key의 경로, 값)의 목록과 init이 걷는 값의 목록. 기록은 checkout을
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

### Requirement: update는 선 repository를 말한다

`update`가 repository 안에서 실행되어 기록을 남겼을 때, 그 repository의 `.claude/settings.json`이 init이 쓸
내용과 이미 같으면 `repository ok converged as it stands — recorded` 한 줄을, kit을 채택했으나 다르면 init이
수렴한다는 한 줄을 내야 한다(SHALL). 파일은 읽을 뿐이며(MUST NOT write), 채택하지 않은 repository에는 줄을
내지 않는다. 그 repository에 묶인 설치본의 update를 CLI가 건너뛰면 실행은 실패로 끝나고 기록하지 않는다.

#### Scenario: 제 pull request로 수렴한 checkout

- **WHEN** init이 쓸 내용을 이미 담은 repository에서 update를 실행하면
- **THEN** 그 한 줄이 나오고 checkout의 어떤 파일도 바뀌지 않는다

#### Scenario: 아직 따라오지 않은 repository

- **WHEN** kit을 채택했으나 settings가 init이 쓸 내용과 다른 repository에서 update를 실행하면
- **THEN** 출력의 한 줄이 init을 가리키고, exit code는 machine의 수렴만을 말한다

#### Scenario: 채택하지 않은 repository

- **WHEN** settings가 kit의 plugin을 켜지 않은 repository에서 update를 실행하면
- **THEN** repository의 줄은 없다

#### Scenario: 그 repository의 설치본이 올라가지 않았다

- **WHEN** update가 실행된 repository에 묶인 설치본의 update를 CLI가 건너뛰면
- **THEN** plugins 항목이 실패로 보고되고 기록은 생기지 않는다
