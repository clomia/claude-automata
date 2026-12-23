# plugin install 레지스트리의 동시 쓰기 — 유실은 어디에 남았는가

> [ARCHIVE 2026-12] 셋째 발견(session이 record를 스스로 만든다)은 2.1.349에서 사라졌다. 계승:
> [project-plugins-first-session-2026.md](project-plugins-first-session-2026.md), 정본: ARCHITECTURE의 update 결정.

- Date: 2026-12-03
- Question: `claude plugin install|uninstall|update`가 동시에 돌 때 머신-전역 레지스트리
  (`installed_plugins.json`)의 record가 유실되는가? init이 다른 repository의 설치본까지 올리는 것은
  안전한가?
- Method: Claude Code 2.1.335, 빈 `CLAUDE_CONFIG_DIR`과 plugin 8개짜리 local marketplace. (1) user scope
  install 8개를 동시에, (2) 두 project에 project scope install 16개를 동시에, (3) 한 project의 uninstall
  8개와 user scope update 8개를 동시에 — 각 round 뒤 레지스트리의 row 수와 세 settings 파일의
  `enabledPlugins`를 셌다. 별도로, settings가 marketplace의 plugin을 켠 scratch directory에서 실제 session을
  띄우고 레지스트리를 앞뒤로 견줬다.

## 발견

- ✅ **레지스트리는 유실되지 않았다.** 세 round의 row 수가 8 → 24 → 16으로 기대와 같았고 32개 호출이 모두
  exit 0이었다. changelog의 수정 둘(2.1.330 "plugins going missing from the installed list when several
  `claude plugin` commands ran at the same time", 2.1.334 "a failed read of the list during an install no longer
  drops other plugins' records")과 맞는다.
- ✅ **project의 `settings.json`은 유실된다.** 한 project에 동시에 돈 project scope install 8개 뒤 그
  project의 `enabledPlugins`에는 key가 하나만 남았다(레지스트리의 row는 여덟 개 모두 있었다). CLI는 그
  파일을 통째로 다시 쓴다 — 들여쓰기와 key 순서도 바뀐다.
- ✅ **session이 record를 스스로 만든다.** settings가 known marketplace의 plugin을 켠 directory에서 session이
  뜨면 그 경로의 project scope row가 생긴다(`claude plugin install` 없이, `installedAt`은 그 순간). 켜지
  않은 directory에서는 생기지 않는다. 그래서 `projectPath`는 채택의 증거가 아니고 `lastUpdated`는 version이
  바뀌지 않아도 움직인다.
- 🔶 Judgment: **init이 machine의 모든 설치본을 차례로 올리는 것은 안전하다** — 레지스트리는 동시 쓰기를
  견디고, init은 한 번에 하나씩 부른다. project scope 설치는 순차로만 한다.

재측정 방법: 위 세 round를 격리된 config에서 그대로 — plugin 여덟 개의 manifest와 skill 한 줄이면 된다.
