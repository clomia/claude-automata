# init-cli Specification

## Purpose
claude-automata 도입의 전제조건 전부를 한 command로 수렴시키는 setup CLI — Claude Code settings, marketplace·plugin 등록, 외부 CLI provisioning.

## Requirements

### Requirement: Marketplace and plugin registration
`init`은 `extraKnownMarketplaces`에 claude-automata marketplace를 map 형식(`{"claude-automata": {"source": {"source": "github", "repo": "clomia/claude-automata"}}}`)으로 등록하되 그 entry의 `source`만 쓰고 다른 key는 보존하며, marketplace manifest(`.claude-plugin/marketplace.json`)의 plugin 가운데 꺼 둔 것(`defaultEnabled: false`)을 뺀 모두를 `enabledPlugins`에 `"<plugin>@claude-automata": true` key로 활성화해야 한다(SHALL). plugin 목록의 single home은 marketplace.json이며, CLI는 package에 동봉된 사본을 읽어야 한다(MUST) — 목록을 코드에 중복하지 않는다.

#### Scenario: 등록 완료
- **WHEN** init이 완료되면
- **THEN** settings에 marketplace 항목과 `ploop`·`refine`·`tx`·`version-up`의 enabled key가 존재하고, 꺼 둔 `principles`의 key는 없다

#### Scenario: repository가 켠 plugin

- **WHEN** settings가 `principles@claude-automata`를 `true`로 두고 있으면
- **THEN** init 뒤에도 그 값은 그대로다

#### Scenario: host가 entry에 둔 key

- **WHEN** settings의 claude-automata marketplace entry에 `source` 말고 다른 key(`autoUpdate` 등)가 있으면
- **THEN** init 뒤 그 key는 그대로이고 `source`는 init의 값이다

### Requirement: External CLI provisioning

`init`은 `gh`, Node.js ≥ 26(`node`·`npm`·`npx` — 가장 새 LTS line이다: kit은 최신에서만 검증하며, tx가 pin한 OpenSpec CLI 자체의 하한은 22.20이다), `repomix`가 PATH에 있는지 검사하고, 없거나
하한 아래인 것은 sudo 없이 사용자 영역에 설치해야 한다(SHALL). 이미 있는 도구는 건너뛰어야 한다(MUST). `openspec`은 설치하지 않는다(MUST NOT) — tx
plugin이 pin된 version을 npx로 fetch하며 pin의 single home은 tx다. `gh` 인증은 자동화하지 않고, 미인증이면 `gh auth login` 안내를 출력해야
한다(SHALL).

#### Scenario: 도구가 이미 있음

- **WHEN** `gh`가 PATH에 있으면
- **THEN** 설치를 건너뛰고 satisfied로 보고한다

#### Scenario: 도구 부재 시 사용자 영역 설치

- **WHEN** `node`가 PATH에 없으면
- **THEN** sudo 없이 사용자 영역에 설치되고 이후 `npx`가 동작한다

#### Scenario: 미지원 platform

- **WHEN** 지원하지 않는 platform(예: Windows)에서 실행하면
- **THEN** 실패한 항목과 수동 설치 안내를 출력하고 나머지 항목은 계속 진행한다

#### Scenario: 하한 아래의 Node

- **WHEN** PATH의 `node`가 26보다 낮으면
- **THEN** 사용자 영역에 새 Node가 설치되고, 보고는 그 설치 경로가 PATH에서 옛 node보다 앞서야 함을 적는다

### Requirement: Target resolution
`init`은 cwd의 git 최상위를 target repo로 해석해 그곳의 `.claude/settings.json`에 기록해야 한다(SHALL). git repo 밖에서 실행되면 아무것도 쓰지 않고 명확한 오류로 실패해야 한다(MUST). 모든 사용자 대면 출력은 English여야 한다(MUST).

#### Scenario: git repo 밖 실행
- **WHEN** git repo가 아닌 directory에서 init을 실행하면
- **THEN** 파일 변경 없이 오류 message와 함께 비정상 종료한다

### Requirement: Release publishing
main에 병합된 `pyproject.toml`의 version이 PyPI에 없으면, release workflow가 `uv build`로 산출물을 만들고 PyPI에 발행해야 한다(SHALL). 이미 발행된 version은 재발행을 시도하지 않아야 한다(MUST NOT). 인증은 GitHub Actions OIDC 기반 Trusted Publishing이어야 하며(SHALL) 장기 token을 repo에 보관하지 않는다(MUST NOT).

#### Scenario: 새 version 병합
- **WHEN** PyPI에 없는 version의 pyproject.toml이 main에 병합되면
- **THEN** workflow가 build·publish를 수행해 해당 version이 PyPI에 존재하게 된다

#### Scenario: 기존 version 재실행
- **WHEN** 이미 PyPI에 존재하는 version으로 workflow가 실행되면
- **THEN** publish를 건너뛰고 성공으로 종료한다

### Requirement: Zero-install 실행

repo root는 Python package `claude-automata`여야 하며, `claude-automata` 실행 파일과 `init` command를 노출해야 한다(SHALL).
package는 PyPI에 `claude-automata`로 발행되어야 하며(SHALL), uv만 설치된 machine에서 `uvx claude-automata@latest init`으로 사전 설치
없이 실행되어야 한다(SHALL). git source 실행(`uvx --from git+https://github.com/clomia/claude-automata claude-automata
init`)도 유효해야 한다(MUST).

#### Scenario: uvx 단축형 실행

- **WHEN** uv만 설치된 machine에서 `uvx claude-automata@latest init`을 실행하면
- **THEN** 캐시 환경 존재 여부와 무관하게 PyPI의 최신 발행 version이 resolve되고 `init` command가 실행된다

#### Scenario: uvx로 실행

- **WHEN** `uvx --from git+<repo-url> claude-automata init`을 실행하면
- **THEN** package가 격리 환경에 resolve되고 `init` command가 실행된다

### Requirement: Stale 실행의 판별

안내되는 실행형은 `@latest`를 포함해야 한다(MUST) — 무지정 `uvx claude-automata`는 캐시된 tool 환경을 재해석 없이 재사용하므로 stale version이 실행될
수 있다. `init`은 첫 줄에 자기 package version을 보고해야 한다(SHALL) — stale 환경의 실행을 산출물에서 판별 가능하게 한다.

#### Scenario: version 자기 보고

- **WHEN** init이 실행되면
- **THEN** 출력 첫 줄에 실행 중인 package version이 나타난다

### Requirement: Compaction window와 위임 깊이의 pin

`init`이 쓰는 `autoCompactWindow=1000000`은 compaction window를 model의 한계까지 열어야 한다(SHALL) — harness의 `auto`는 1M
model을 400K에서 compact한다(2.1.334). `env.CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH="5"`는 mission worker들의 위임 tree 깊이를
harness default 표류(5→1→3, release마다 변동)로부터 pin해야 한다(SHALL) — orchestration 환경 계약이다: ploop loop 기계 자체는 depth
1에서 닫히며, 값 `5`는 nesting 도입 시(2.1.172) 공식 cap이다.

#### Scenario: nested-subagent depth 확보

- **WHEN** init이 완료되면
- **THEN** settings의 `env.CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`가 `"5"`로 설정되어 mission worker들의 위임 tree 깊이가 harness default 표류와 무관하게 고정된다

### Requirement: Permission mode를 쓰지 않는다

`init`은 `permissions.defaultMode`를 쓰지 않아야 한다(MUST NOT) — harness는 project·local settings의
`bypassPermissions`·`auto`를 무시하고, 그 무시된 값이 user settings의 mode를 가린다(`bypassPermissions`는 session을 Manual로,
`auto`는 built-in default로 떨어뜨린다). 무인 run의 mode는 run 자신이 시작 시점에 검사한다(unattended-runs). 기존
`permissions.defaultMode`가 project scope에서 무시되는 값(`bypassPermissions`·`auto`)이면 제거해야 한다(SHALL) — 이전 init이 쓴 값의
수렴이다. 그 밖의 값은 보존한다.

#### Scenario: 무시되는 mode의 수렴

- **WHEN** 이전 init이 쓴 `permissions.defaultMode="bypassPermissions"`가 있는 settings에서 init을 실행하면
- **THEN** `permissions.defaultMode`가 제거되고 `permissions`의 다른 하위 key는 남는다

### Requirement: Plugin cache의 결정론적 수렴

`init`은 settings 선언에 더해 `claude` CLI로 plugin cache를 직접 수렴해야 한다(SHALL): `claude plugin marketplace add
clomia/claude-automata`(idempotent) 후 `claude plugin marketplace update claude-automata`로 listing을 최신화하고,
설치본을 발행된 version으로 올린 뒤(설치본의 update requirement), marketplace manifest의 각 plugin 중 target
repo에 project scope로 미설치인 것을 `claude plugin install <name>@claude-automata --scope project`로 설치한다.
재실행은 idempotent해야 한다(MUST).

#### Scenario: 미설치 repo에서 결정론적 설치

- **WHEN** plugin이 없는 repo에서 claude CLI가 있는 상태로 init이 실행되면
- **THEN** marketplace가 등록·최신화되고 manifest의 전 plugin이 project scope로 cache에 설치되며, 설치된 목록이 보고된다

#### Scenario: 부분 실패는 계속 진행한다

- **WHEN** 일부 plugin의 install이 실패하면
- **THEN** 나머지 plugin 설치는 계속되고 실패 항목과 사유가 보고되며 init은 비정상 종료 code를 반환한다

### Requirement: 설치 판별의 oracle

설치와 version의 판별은 `claude plugin list --json`을, 발행된 version은 CLI가 최신화한 catalog(`claude plugin
marketplace list --json`의 `installLocation`)를 oracle로 해야 한다(MUST) — CLI 출력 산문을 파싱하지 않는다.
update의 결과는 `--json`의 한 줄과 exit code로 읽는다.

#### Scenario: 기설치 repo의 재실행

- **WHEN** 전 plugin이 이미 project scope로 설치된 repo에서 init이 재실행되면
- **THEN** 설치 시도 없이 satisfied로 보고된다

### Requirement: claude CLI 탐지와 유예

`claude` CLI는 실행 셸의 PATH뿐 아니라 표준 설치 위치(`~/.local/bin/claude`, `~/.claude/local/claude`)에서도 탐지해야 하며(SHALL), 찾으면
그 경로로 claude 관리 명령을 실행해야 한다(MUST) — `~/.local/bin`이 PATH에 없는 셸의 false-deferral을 막는다. 어디에서도 찾지 못할 때만 실패가 아니라
유예로 보고하고(SHALL), 유예 note는 결정론적 remedy(claude를 PATH에 올린 뒤 init 재실행, 또는 `claude plugin install
<plugin>@claude-automata --scope project`)를 안내해야 한다(SHALL) — settings 선언은 install
레지스트리(`installed_plugins.json`)를 populate하지 않아(실측) lazy 설치를 약속하지 않는다.

#### Scenario: PATH 밖 표준 위치의 claude로 설치

- **WHEN** `claude`가 실행 셸의 PATH에는 없지만 표준 설치 위치에 존재하는 환경에서 init이 실행되면
- **THEN** 유예되지 않고 그 경로의 claude로 marketplace·plugin이 수렴되며, 설치된 목록이 보고된다

#### Scenario: claude CLI 부재 시 유예

- **WHEN** `claude`가 PATH에도 표준 설치 위치에도 없는 환경에서 init이 실행되면
- **THEN** plugin 단계는 유예로 보고되고, claude를 PATH에 올린 뒤 init 재실행(또는 명시적 `claude plugin install --scope project`)을 안내하는 note가 출력된다

### Requirement: Python 판정

`init`은 plugin의 hook runner가 uv에게서 받는 interpreter가 final release가 되게 해야 한다(SHALL): pre-release면
final release의 설치를 시도하고, 그래도 pre-release면 실패로 보고하며 uv의 update를 안내해야 한다(SHALL) —
kit의 Python 하한을 pre-release로만 아는 uv가 설치한 pre-release는 final이 곁에 설치될 때까지 uv의 선택으로
남고, 그 설치는 현행 uv만 할 수 있다.

#### Scenario: final release

- **WHEN** runner가 받는 interpreter가 final release면
- **THEN** python 항목이 그 version과 함께 satisfied로 보고된다

#### Scenario: 낡은 uv가 남긴 pre-release

- **WHEN** runner가 받는 interpreter가 pre-release이고 uv가 final release를 설치할 수 있으면
- **THEN** init이 그것을 설치하고 python 항목이 satisfied로 보고된다

#### Scenario: uv 자체가 낡음

- **WHEN** 설치를 시도한 뒤에도 runner가 받는 interpreter가 pre-release면
- **THEN** python 항목이 실패로 보고되고 note가 `uv self update` 뒤의 재실행을 안내한다

### Requirement: 설치본의 update

`init`은 최신화한 catalog에 대어, 이 machine의 모든 설치본 — 어느 scope, 어느 repository의 것이든 — 을 발행된
version으로 올려야 한다(SHALL): 뒤처졌거나 load에 실패하는 것을 `claude plugin update <name>@claude-automata
--scope <scope>`로, 그 repository에서. catalog는 machine의 것이어서 최신화 뒤에 남은 설치본은 load에 실패할
수 있다. 사라진 repository의 설치본, managed 설치본, catalog가 발행하지 않는 plugin은 건드리지 않아야
한다(MUST NOT). CLI가 올렸다고 보고한 것만 올린 것이다 — 건너뛴 update는 뒤처진 채다.

#### Scenario: 뒤처진 설치본

- **WHEN** user scope나 어느 repository의 설치본이 발행된 version보다 낮으면
- **THEN** init이 그것을 그 scope에서 올리고 plugins 항목이 옛 version과 새 version을 보고한다

#### Scenario: CLI가 건너뛴 update

- **WHEN** CLI가 update를 올리지 않고 끝내면(다른 session이 그 version folder를 쓰는 중일 때처럼)
- **THEN** 이 repository나 user scope의 설치본이면 plugins 항목이 실패로 보고되고, 다른 repository의 것이면 그
  repository에서 마칠 일로 보고되며 이 repository의 수렴은 이어진다

#### Scenario: 이미 현행인 machine

- **WHEN** 모든 설치본이 발행된 version이고 load에 실패하는 것이 없으면
- **THEN** init은 update를 한 번도 부르지 않는다

#### Scenario: 읽히지 않는 catalog

- **WHEN** 발행된 version을 읽을 수 없으면
- **THEN** init은 어떤 설치본도 현행으로 치지 않고 아는 plugin 전부에 update를 부른다

### Requirement: Claude Code 판정

`init`은 plugin을 건드리기 전에 Claude Code가 plugin이 도는 release 이상인지 보고해야 한다(SHALL). 그보다 낮으면
실패로 보고하고 update를 안내하며, marketplace와 설치본을 그대로 두어야 한다(MUST) — 낮은 Claude Code 아래에서
최신화된 catalog는, 올릴 수 없는 설치본을 load 불가로 남긴다.

#### Scenario: 현행 Claude Code

- **WHEN** Claude Code가 plugin manifest의 `engines`가 말하는 release 이상이면
- **THEN** claude 항목이 satisfied로 보고되고 plugin 수렴이 이어진다

#### Scenario: 낮은 Claude Code

- **WHEN** Claude Code가 그 release보다 낮으면
- **THEN** claude 항목이 실패로 보고되고, init은 catalog를 최신화하지도 설치본을 올리지도 않으며, 수렴을 기록하지 않는다

### Requirement: machine만의 update

`claude-automata update`는 machine의 것만 수렴해야 한다(SHALL): 도구, Claude Code 판정, machine의 모든
설치본의 update. repository에 쓰지 않아야 한다(MUST NOT) — settings를 쓰지 않고, plugin을 project scope로
설치하지 않는다. git repository 밖에서도 돌아야 한다(MUST). 출력과 exit code는 init의 같은 항목들과 같다.

#### Scenario: 채택하지 않은 repository에서

- **WHEN** settings가 kit의 plugin을 켜지 않은 repository에서 update를 실행하면
- **THEN** 그 repository에는 아무것도 생기지 않고, machine의 설치본은 발행된 version이 된다

#### Scenario: repository 밖에서

- **WHEN** git repository가 아닌 directory에서 update를 실행하면
- **THEN** 오류 없이 같은 일을 한다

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

### Requirement: Init은 전제조건을 settings에 합쳐 쓴다

`init`은 target repo의 `.claude/settings.json`에 다음을 merge-write해야 한다(SHALL): `autoMemoryEnabled=false`, `autoCompactEnabled=true`,
`autoCompactWindow=1000000`, `idleCompaction=false`, `model="opus[1m]"`, `env.CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH="5"`,
`env.CLAUDE_CODE_RETRY_WATCHDOG="1"`. 기존 파일의 다른 key와 `permissions`·`env`의 다른 하위 key는 보존해야 한다(MUST). 재실행은
idempotent해야 한다(MUST).

#### Scenario: settings 파일 부재

- **WHEN** `.claude/settings.json`이 없는 repo에서 init을 실행하면
- **THEN** 전제조건 key 전부(`env.CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` 포함)를 담은 파일이 생성되고, `permissions.defaultMode`는 없다

#### Scenario: 기존 settings 보존

- **WHEN** 무관한 key(`statusLine` 등)·`permissions.allow`·기존 `env` 항목을 가진 settings가 이미 있으면
- **THEN** 무관한 key·`permissions.allow`·기존 `env` 항목은 그대로 남고 전제조건 key(신규 `env.CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` 포함)만 설정된다

#### Scenario: 재실행 수렴

- **WHEN** init을 두 번 실행하면
- **THEN** 두 번째 실행 후 파일 내용이 첫 실행 결과와 동일하다

#### Scenario: thinking은 쓰지 않는다

- **WHEN** `alwaysThinkingEnabled`를 정한 settings에서, 또는 정하지 않은 settings에서 init을 실행하면
- **THEN** 그 key는 실행 전과 같다

#### Scenario: 오래 쉰 session

- **WHEN** init이 수렴한 repo의 session이 20만 token을 넘긴 채 한 시간을 쉬면
- **THEN** 그 context는 compact되지 않는다

#### Scenario: 한도에 닿은 turn

- **WHEN** 그런 session의 turn이 usage limit에 닿으면
- **THEN** turn은 메뉴로 끝나지 않고 풀릴 때까지 기다린다
