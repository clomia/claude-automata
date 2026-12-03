# Design — update-convergence

## Context

강제(plugin)와 공급(init·seed·기억의 형태)은 한 쌍으로 배포되지만 따로 움직인다. plugin은 사람이 `/plugin`에서
올리거나 운영자의 자동 추종으로 오른다. 공급은 누가 부르지 않으면 그대로다.

## Decisions

1. **수렴의 정의를 새로 쓰지 않는다.** `INSTALL.md`는 상태를 서술하므로 update 뒤에도 그대로 다시 읽힌다.
   skill의 지시는 그 문서를 가리킬 뿐이다 — 절차를 두 번째로 쓰면 두 home이 갈린다.
2. **계기는 "init이 돌았다"는 사실에서 나온다.** 기록의 writer는 init이다. 그래서 새 설치는 기록과 함께
   태어나 안내를 듣지 않고, 기록이 없는 옛 repository는 전부 한 번 듣고, 손으로 돌린 init도 안내를 거둔다.
   - 기각: skill이 불릴 때 기록하는 길 — 새 설치가 설치 직후 수렴하라는 안내를 듣고, 손으로 돌린 init이
     안내를 거두지 못한다.
   - 기각: plugin version을 기록해 견주는 길 — init이 "이 session의 plugin"을 고르는 규칙을 한 벌 더 갖게
     된다. 시각 하나면 족하다: plugin의 `lastUpdated` 대 init의 수렴 시각, 같은 machine의 시계.
3. **기록은 machine의 것이다** — `~/.local/share/claude-automata/converged.json`, init이 제 도구를 두는 자리.
   repository에 두면 한 machine의 수렴이 다른 machine의 수렴으로 읽힌다(도구는 machine마다 다르다). key는
   repository root의 realpath이고, plugin은 session directory의 git toplevel로 찾는다.
4. **수렴은 사람이 부른다.** session 시작에 init을 돌리는 hook은 도는 환경의 settings와 도구를 운영자 모르게
   바꾸고, plugin 등록부의 동시 쓰기와 경합한다. skill은 model이 부를 수 없다 — 진행 중인 loop가 수렴 작업으로
   빠지지 않는다.
5. **update가 먼저다.** plugin이 발행본보다 뒤면 update 안내만 보인다 — 곧 바뀔 version에 수렴하는 것은
   헛일이다. update가 끝나면 `lastUpdated`가 움직여 수렴 안내가 선다.
6. **읽히지 않으면 말하지 않는다.** plugin의 변경 시각이나 repository가 읽히지 않으면 안내는 없다 —
   unknown을 경보로 읽지 않는다. 읽히지 않는 기록만은 없는 기록으로 친다: 안내가 부르는 init이 그 기록을
   새로 쓴다. 안내가 없다는 것은 수렴의 증명이 아니다 — oracle은 여전히 init의 출력이다.
7. **지시는 확장의 context로 간다.** 호출된 skill 본문은 compaction마다 다시 붙는다 — 한 번의 지시가 본문에
   있으면 되살아난다(ploop 결정 28·29와 같은 이유).
8. **uv의 낡음은 runner가 받는 interpreter로 본다.** init은 hook runner가 청하는 그대로 uv에게 청해 본다
   (`uv run --no-project --python ">=3.15"`). 하한을 pre-release로만 아는 uv는 그 pre-release를 설치하고
   (uv 0.11.17 실측: 3.15.0b1), 그것은 uv를 올린 뒤에도 final이 곁에 설치될 때까지 uv의 선택으로 남는다
   (verify 실측: `uv self update`만으로는 바뀌지 않는다). 그래서 init이 설치를 시도하고 다시 본다 — 그래도
   pre-release면 uv 자체가 낡은 것이고, 그때의 안내(`uv self update` 뒤 재실행)는 실제로 듣는다. version
   표는 필요 없다.

9. **이름을 바꾼다: `version-up`.** alert만 하던 plugin이 수렴의 진입점을 얻었다. 옛 이름으로 새 기능을
   먼저 내보내지 않는다 — 그 설치본이 고아가 되어 옛 command를 안내하게 된다. 그래서 이 변경 하나에 싣는다.
10. **이전은 update 경로가 스스로 한다**(격리된 config와 local marketplace로 실측 2026-12-03, 2.1.335):
    dependent(ploop)를 새 version으로 올리면 새로 선언된 dependency(`version-up`)가 함께 설치된다. 옛
    이름의 설치본은 enabled로 남되 `Plugin … not found in marketplace`로 load에 실패한다 — hook이 돌지 않아
    안내가 겹치지 않지만, plugin 목록에 오류로 남는다. `claude plugin uninstall <옛 이름> --scope <scope>`가
    그것과 settings의 key를 지운다. 그래서 회수는 init의 일이다: 수렴의 한 부분이고, 이 이름 변경이 방금
    만든 update 경로의 첫 실전이다. 닿는 범위는 machine 전역과 이 repository다 — 다른 repository의 것은 그
    repository의 수렴이 거둔다. **거둘 것은 이름으로 든다**(`settings.RETIRED`): "manifest에 없는 전부"로
    판정하면, 새 plugin이 발행된 뒤의 낡은 init(캐시된 `uvx`)이 그 plugin을 machine 전역에서 지운다(verify
    지적) — 파괴는 겨눈 것에만 닿아야 한다.
    - 기각: marketplace manifest의 `renames`(공식 기능 — 옛 이름을 새 이름에 잇는다). 같은 조건에서 실측:
      marketplace update가 user·project settings의 `enabledPlugins` key를 새 이름으로 고쳐 쓰지만, 그 뒤
      dependent의 update는 새 plugin을 설치하지 않는다(등록부에도 cache에도 없다 — 공식 문서도 git
      marketplace에서는 사람이 한 번 `/plugin install`해야 한다고 적는다). 수렴을 알릴 plugin이 load되지
      않으니 수렴이 시작되지 않는다. `renames` 없이는 dependency 자동 설치가 새 plugin을 들이고, 그 plugin의
      안내가 옛 것을 거둘 수렴을 부른다.

## Risks

- `lastUpdated`는 `claude plugin list --json`의 field다(2.1.335 실측). 사라지면 안내가 조용해진다(결정 6) —
  수렴 자체는 영향받지 않는다.
- 이 변경이 실린 release로 올린 모든 repository가 기록이 없어 한 번 안내받는다 — 의도한 거동이다.
