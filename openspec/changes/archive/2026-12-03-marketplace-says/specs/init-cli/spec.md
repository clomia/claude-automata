## REMOVED Requirements

### Requirement: 발행이 끝난 plugin의 회수

**Reason**: init reached only the repository it ran in and the user scope; the marketplace manifest now names what it stopped publishing, and Claude Code switches it off on every machine that receives the catalog.
**Migration**: update-convergence "The marketplace names what it stopped publishing". init no longer uninstalls or edits settings for such a plugin; an old install stays as a disabled copy.

## MODIFIED Requirements

### Requirement: machine만의 update

`claude-automata update`는 machine의 것만 수렴해야 한다(SHALL): 도구, Claude Code 판정, machine의 모든
설치본의 update. repository를 읽거나 쓰지 않아야 한다(MUST NOT) — settings를 쓰지 않고, plugin을 project
scope로 설치하지 않고, 수렴을 기록하지 않는다. git repository 밖에서도 돌아야 한다(MUST). 출력과 exit code는
init의 같은 항목들과 같다.

#### Scenario: 채택하지 않은 repository에서

- **WHEN** settings가 kit의 plugin을 켜지 않은 repository에서 update를 실행하면
- **THEN** 그 repository에는 아무것도 생기지 않고, machine의 설치본은 발행된 version이 된다

#### Scenario: repository 밖에서

- **WHEN** git repository가 아닌 directory에서 update를 실행하면
- **THEN** 오류 없이 같은 일을 한다
