# 같은 plugin의 install이 여럿일 때 — 어느 것이 실리는가

- Date: 2026-12-30
- Question: `installed_plugins.json`에 한 plugin의 row가 여럿이면(user·project·local, 하위 folder, worktree) session은 어느 version을
  싣는가? `claude plugin update`는 어느 row를 옮기는가?
- Method: Claude Code 2.1.354, macOS. 규칙을 가르는 8개 조합은 2.1.334와 2.1.358에서도 같았다. 조합마다 빈 `CLAUDE_CONFIG_DIR`과 `HOME`, 모델은 localhost의 대역(`tests/live_session.py`의 것). 한
  plugin의 옛 version과 새 version을 cache에 두고 row의 scope·자리·순서를 바꿔 대화형 session을 띄운 뒤, debug log가 이름 댄 cache 경로를 읽었다. 31개 조합.

## 발견

- ✅ **닿는 row 가운데 `claude plugin list --json`의 첫째가 실린다.** 순서만 뒤집으면 실리는 version도 뒤집힌다. scope의 우선순위도, 더 새
  version도 보지 않는다.
- ✅ **닿는다는 것은 같은 repository라는 뜻이다.** user·managed scope의 row와, 같은 git repository의 어느 folder·어느 linked worktree에서
  만든 row가 닿는다 — 하위 folder의 row가 root의 session에, worktree의 row가 본 checkout에. 사라진 하위 folder의 row도 닿고, 사라진 worktree의
  row는 닿지 않는다. 안에 든 별개의 repository에는 닿지 않는다. git 밖에서는 같은 folder뿐이다.
- ✅ **session이 row를 덧붙인다.** plugin이 user scope에 있고 session의 folder가 가진 `.claude/settings.json`이 그것을 켜면, 그 folder의
  project scope row가 목록 끝에 생긴다. 끝이므로 실리지 않는다.
- ✅ **`claude plugin update --scope <s>`는 그 scope에서 닿는 첫째 row를 옮긴다.** 뒤의 row는 그 folder에서 불러도 `up_to_date`로 답하고 그대로다.
  그래서 실리는 row는 언제나 옮길 수 있고, 옮길 수 없는 row는 실리지 않는다. update는 순서를 바꾸지 않는다.
- ✅ **root의 settings는 하위 folder의 session에 닿지 않는다.** root의 `.claude/settings.json`만 plugin을 켠 repository의 하위 folder에서는
  project scope의 install이 실리지 않는다.
- ❓ 문서(plugins/loading, plugins/cli-reference, 2026-12-30)는 이 순서를 말하지 않는다.

재측정 방법: 격리된 config에서 `installed_plugins.json`의 row 순서를 손으로 바꾸고 `--debug-file`의 cache 경로를 읽는다.
