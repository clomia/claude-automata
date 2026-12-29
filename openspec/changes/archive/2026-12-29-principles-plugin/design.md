# principles-plugin — design

- **hook이 나른다.** output style은 main에만 닿는다(문서, 2.1.354). `.claude/rules`는 agent에도 닿지만 repository마다 사본이 된다.
  plugin의 `CLAUDE.md`는 읽히지 않는다. SessionStart와 SubagentStart의 context는 둘 다에 닿고, 같은 글을 harness가 겹쳐 놓지 않는다.
- **꺼 두는 것은 harness의 자리다.** marketplace 항목의 `defaultEnabled: false`. kit을 들인 repository는 이 글을 청한 적이 없다.
- **켜는 것은 repository의 한 줄이다.** `enabledPlugins`의 `true`. `init`이 적은 SessionStart hook이 새 clone에서도 설치하고, 이미 적힌
  `true`는 그대로 남는다(실측).
- **sh로 쓴다.** agent가 시작할 때마다 돈다. 하는 일은 file 둘을 이어 JSON에 담는 것뿐이다.

기각: refine이 plugin의 글을 읽기 — plugin은 서로를 모른다. 사본을 두고 test가 묶는다.
