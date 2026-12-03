claude-automata는 자신이 배포하는 plugin을 이 머신에서 dogfooding한다. `claude plugin
install|uninstall|update`·`uvx claude-automata init`은 머신-전역
`~/.claude/plugins/installed_plugins.json`(모든 project가 공유하는 install 레지스트리)을
재작성한다. 예전에는 동시 session과 race하면 형제 project의 install record를 clobber했다 — 이 repo
개발이 실제로 형제 project들을 깨뜨렸다. 2.1.330·2.1.334가 그 유실을 고쳤으나(실측:
`docs/research/plugin-registry-concurrency-2026.md`) test가 이 머신의 실제 설치를 바꿀 까닭은 여전히
없고, 한 project에 동시에 도는 project-scope install은 지금도 그 project의 `settings.json`에서 서로의
key를 잃는다.

**plugin 편집 테스트는 install하지 말고 세션-한정 로드를 써라** (공식 방식):

    claude --plugin-dir ./plugins/ploop     # 반복 지정으로 여러 개: --plugin-dir A --plugin-dir B

레지스트리에 아무것도 쓰지 않고 working-tree 편집을 그대로 로드한다(반영은 `/reload-plugins`).
scratch project의 settings로 kit의 plugin을 켜지는 마라 — 그런 directory에서 session이 뜨면 harness가
그 경로의 install record를 스스로 만든다.

`init`의 설치 흐름 자체를 end-to-end로 검증할 때만(드묾) 실제 `claude plugin install`이 돈다 —
그땐 `CLAUDE_CONFIG_DIR=<빈 dir>`로 격리하라. 자동 test는 `run_claude`를 monkeypatch하므로 실
CLI를 안 부른다.
