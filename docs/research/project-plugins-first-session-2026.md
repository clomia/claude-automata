# 새 clone의 첫 session — repository가 켠 plugin은 언제 실리는가

- Date: 2026-12-23
- Question: repository의 settings가 켠 plugin은 새 machine·새 clone의 첫 session에 실리는가? 실리지 않는다면,
  commit된 `SessionStart` hook이 그 session 안에서 그것을 고칠 수 있는가, 그때 무엇이 함께 움직이는가?
- Method: Claude Code 2.1.357, macOS. machine마다 새 `HOME`·`CLAUDE_CONFIG_DIR`과 물려받지 않은 환경(`env -i`), 모델은
  localhost의 가짜 Messages API(요청 본문을 기록한다). 대화형 session은 tmux로 몰고 화면·`/plugin`의 Errors·첫 요청의
  본문을, `claude -p`는 `init` event의 `plugins`를 읽었다. repository는 `claude-automata init`이 쓰는 settings를 commit한
  것과 그 clone들. 까닭과 시점은 공식 문서(plugins/loading, plugins/cli-reference)와 changelog에서 찾아 실측에 댔다.

## 발견

- ✅ **실리지 않는다 — 2.1.349(2026-12-16)부터.** 대화형 session은 `is on in project settings but isn't installed here`를
  plugin마다 하나씩 띄운다. `claude -p`는 신뢰한 folder에서도 plugin 0개로 돌고 **아무 말도 하지 않는다**. changelog:
  "Changed interactive sessions to stop loading uninstalled plugins from a project's `enabledPlugins`". 2.1.335에서는
  session이 스스로 실었다([plugin-registry-concurrency-2026.md](plugin-registry-concurrency-2026.md)).
- ✅ **session 시작의 hook이 설치하면 그 session에 실린다** (changelog 2.1.337·2.1.339). 동기 hook이라 먼저 친 prompt도
  기다린다: 첫 요청이 plugin의 skill·agent·`SessionStart` 맥락을 모두 싣고 나갔고 Errors는 비었다. folder 신뢰 창을 거친
  session과 신뢰한 적 없는 folder의 `claude -p`에서도 같았다. 이미 열린 session도 밖에서 설치한 plugin을 다음 prompt부터
  싣는다 — 재시작이 필요한 것은 `model`처럼 시작 때만 읽는 key다.
- ✅ **보통의 설치는 machine의 catalog를 먼저 옮긴다.** 한 release 뒤의 catalog에서 `claude plugin install`은 HEAD를 발행본으로
  옮겼고, `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1` 아래에서는 그대로 두고 그 version을 설치했다. 후자는 catalog가 있으면
  network 없이도 된다.
- ✅ **project scope 설치가 추적 파일을 쓰는 것은 값이 바뀔 때뿐이다.** key가 이미 `true`면 들여쓰기가 다른 파일도 그대로였다.
  `false`면 `true`로 바꾸며 key 순서까지 다시 썼다. 두 session이 한 clone에서 동시에 설치해도 record는 하나씩이고 파일은
  그대로였다.
- ✅ **"여기 없는 것"은 harness가 센다.** `claude plugin list --json --available`의 `available`에는 이 checkout에 닿지 않는
  plugin만 있다: 다른 clone에만 설치된 것은 나오고, user scope의 것과 본 checkout이 설치한 것(linked worktree에서)은 나오지
  않는다. `claude plugin details`의 exit code는 이것을 가리지 못한다 — 다른 clone의 설치에도 0이다.
- ✅ 비용: 새 machine의 설치 전부 6–8초(그중 marketplace clone 3초), 그 machine의 다음 clone 2초, 갖춘 checkout의 확인
  0.7초. 같은 때 병렬로 도는 version-up의 hook이 0.75초다.
- ❓ cloud session은 재지 않았다. 문서는 repository의 hook이 거기서도 돌고 marketplace 선언은 무시된다고 말한다.

재측정 방법: 빈 `HOME`·`CLAUDE_CONFIG_DIR`에서 `init`을 마친 repository를 clone해 session을 열고 `/plugin`의 Errors를 본다;
hook을 뺀 settings로 한 번 더.
