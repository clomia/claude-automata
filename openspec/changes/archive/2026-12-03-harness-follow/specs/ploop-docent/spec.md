## MODIFIED Requirements

### Requirement: Data dir 해석 체인

resolver는 data dir를 `--data-dir` flag → `CLAUDE_PLUGIN_DATA` env → Claude directory의
`plugins/data/ploop-*` glob 순으로 해석해야 한다(SHALL). Claude directory는 `CLAUDE_CONFIG_DIR`이고, 없으면
`~/.claude`다. 빈 문자열 flag·env는 미설정으로 취급해야 한다(MUST).

#### Scenario: 빈 flag는 env로 fallback

- **WHEN** `--data-dir ""`와 유효한 `CLAUDE_PLUGIN_DATA` env로 resolver를 실행하면
- **THEN** env가 가리키는 data dir가 사용된다

### Requirement: Transcript 해석

resolver는 session마다 main transcript를 Claude directory(`CLAUDE_CONFIG_DIR`, 없으면 `~/.claude`)의
`projects/*/{session}.jsonl` glob으로 찾아 그 절대 경로와 worker 기록 위치(`{project
dir}/{session}/subagents/agent-*.jsonl`)를 출력해야 한다(SHALL). transcript를 찾지 못하면 그 사실을, subagents
dir가 없으면 부재를 명시해야 한다(MUST).

#### Scenario: transcript 존재

- **WHEN** session의 transcript가 Claude directory의 `projects/` 아래에 존재하면
- **THEN** 그 절대 경로와 `{session}/subagents` worker 기록 경로(부재 시 absent 표기)가 출력된다

#### Scenario: 옮겨진 Claude directory

- **WHEN** `CLAUDE_CONFIG_DIR`이 다른 directory를 가리키면
- **THEN** transcript는 그 directory의 `projects/` 아래에서 찾아진다
