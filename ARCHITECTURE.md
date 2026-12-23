# claude-automata architecture

**claude-automata는 24시간 주도권을 갖는 자율 agent 환경이다.** 사용자는 event type 중
하나이며, loop는 사용자가 제공한 anchor로 정박된다. repository에 기여하는 주체는 전부
Claude Code agent다(설계 전제) — 인간은 목적을 제공하고 관찰할 뿐, 쓰기 경로의 참여자가
아니다. 세 plugin이 하나의 system을
이룬다 — **ploop은 작업기억 기반 장기 loop**(git 미추적, advisor가 메타인지), **tx는 장기기억
기반 정합 mechanism**(응고 gate),
**refine은 환경 청소기**(장기기억·코드·system의 유지보수 주기).

이 문서는 생태계 정본이다 — plugin들이 어떻게 하나로 합성되는지, 그 접면과 횡단 정책만
소유한다. 각 구성요소의 내부는 소유 정본이 담당한다 — 한 사실은 한 곳에만 존재한다.

## 진입점 지도

| 정본 | 소유 |
|---|---|
| [MEMORY.md](MEMORY.md) | 기억 system 전체 — 작업기억/장기기억, 두 표면(spec·docs), 승격 routing, 불변식, OpenSpec seam, docs 표면 규약과 그 운반 |
| [plugins/ploop/ARCHITECTURE.md](plugins/ploop/ARCHITECTURE.md) | advisor loop 설계 결정 전체 (내부 용어 포함) |
| [plugins/tx/README.md](plugins/tx/README.md) | transaction model · base 해석 · 닫힘의 두 끝(land·park) · guard hook · seed · verify stage |
| plugins/refine/skills/\*/principles.md | 각 정제 workflow의 판단 axiom |
| [openspec/specs/init-cli/spec.md](openspec/specs/init-cli/spec.md) | init CLI — 전제조건 수렴(settings·marketplace·외부 CLI provisioning) 요구사항 |
| [README.ko.md](README.ko.md) / [README.md](README.md) | 관문·사용 (사람 대상, 한·영 쌍) |
| [INSTALL.md](INSTALL.md) | 설치 — installed state 술어 (설치 수행 agent 대상) |

기억 domain 용어(작업기억·장기기억·응고·표면·정본)는 MEMORY.md가, ploop 내부 용어(advisor
loop·main·anchor·advice)는 ploop 정본이 소유한다 — 여기 재정의하지 않는다.

## plugin 접면 계약

- **ploop × tx — Stop hook 동거.** 두 plugin은 조정 코드 없이 같은 Stop event를 hook한다.
  tx git-sync는 `stop_hook_active`(hook 유발 연속 정지)에서 조기 반환하고 ploop은 그 field를 보지
  않으므로, ploop이 정지를 막아 이어가는 round 체인의 **내부 정지**에는 rebase nudge가
  끼어들지 않는다 — round 중의 rebase는 진행 중 분석을 무효화하기 때문이며, **이것은 우연이
  아니라 계약이다**(이 절이 그 계약의 기록이다). 체인 **진입 정지**(launch 후 첫
  정지·background 대기 후 재개 정지)에서는 두 hook이 함께 fire해 ploop의 지침(round directive·hold)과
  rebase nudge가 같이 주입되고 수행 순서는 main이 정한다. 장기 loop의 remote 정합 인지는 이 진입 정지들과
  main의 auto-compaction마다 fire하는 branch-state-warn(SessionStart `compact` matcher — subagent의
  compaction에도 오는 event라 main에게만 답한다: worker가 round 한가운데서 rebase를 권유받지 않게)이 유지하고,
  정합의 보증 자체는 close의 강제 fetch·rebase·CI가 소유한다 — loop 중 nudge는 신선도
  최적화이지 무결성 요건이 아니다.
- **잔여 책임 분할 — ploop은 잠을 상한하고, tx는 land에 청산한다.** 작업이 machine에 남기는
  흔적의 책임은 겹치지 않는다: ploop heartbeat는 armed loop의 기절을 3h로 상한할 뿐 아무것도
  치우지 않고, 실행 환경의 무결은 tx의 land가 gate한다 — transaction에서 생겨난 것이 base에
  실렸거나 소멸했어야 land가 끝난다(park된 transaction의 것은 그 stack의 land까지 남는다). 잔여의 형태는 어느 쪽도 열거하지 않는다(형태 목록은 harness
  진화마다 자라는 부채다) — 탐지·처분은 agent 판단이다.
- **refine × tx — 청소도 gate를 지난다**(MEMORY 불변식 1). 접면은 그 gate 하나다: refine은 tx를
  참조하지 않는다(무종속 계약). refine run의 halt 구간(빈 background 정지)에 tx git-sync nudge가
  닿는 것은 알려진 접촉이고, 그 처방은 plugin 결합이 아니라 tx의 사용자 command
  (`/tx:git-sync-off`·`on`)다 — in-flight 구간은 tx의 worktree 대기 defer가 이미 비켜간다.
- **ploop × 기억 — loop는 repo를 오염하지 않는다.** ploop의 모든 상태는 repo 밖에 있다. repo로
  들어가는 유일한 경로는 응고(MEMORY 승격 routing)이며, launch rules의 승격 문구는
  행선("repo로")만 지시하고 gate·도구·세계관 어휘를 싣지 않는다 — gate의 정체는 tx
  자신의 guard 표면(쓰기 순간의 deny·SessionStart warn)이 가르치므로, tx 미설치 환경에 죽은
  구절도 미해결 어휘도 남지 않는다.
- **multi-instance — 동시성의 단위는 worktree, 수렴 지점은 origin이다.** tx 상태는 worktree 격리·
  ploop 상태는 session keying이다.
- **project-unit 격리 — install cache는 execute-only다.** plugin은 세션 스코프(머신-전역인
  user·managed scope + 현재 project)와 전역 참(published manifest, Python toolchain)만 읽는다.
  전역 write는 선언된 전제의 idempotent provisioning(uv-managed Python) 하나뿐 — cache는
  ephemeral·머신 공유라 그 안의 상태는 곧 타 project 오염이다. 각 bin runner는 stdlib-only entry를
  `uv run --no-project`로 source에서 직접 실행하며, `$0`에서 자기 root를 해석하고 module 해석을
  그 root에 고정해(-P·-B·-s) caller의 env·cwd·user site와 절연한다. runner 이름은 `-hook` 접미다 —
  plugin `bin/`은 Bash PATH에 주입되므로 bare 이름은 namespace 오염이다. 강제는
  `tests/test_plugin_runtime.py`. 의존성이 생기는 미래 plugin은 cache가 아니라
  CLAUDE_PLUGIN_DATA에 manifest-diff 패턴으로 환경을 둔다.
- **무인 계약 (ploop·refine) — 자율 run은 사람을 기다리지 않는다.** loop·workflow는 bypassPermissions
  session에서만 시작하고(시작 시점의 effective mode — hook 입력으로 판정), 시작한 session은 끝까지
  무인이다: 남은 dialog(권한 요청·질문·plan 승인·MCP elicitation)는 각 plugin의 guard가 deny·decline으로
  답하며 allow하지 않는다 — 기다림을 없앨 뿐 승인을 대신하지 않는다. 범위 판정은 각 plugin이 소유하고
  (ploop: loop를 launch한 session — ploop 결정 25, refine: 자기 workflow를 발사한 session), 답은 두 plugin이
  글자 그대로 같다. 공유 plugin·공유 marker는 두지 않는다 — plugin 상태는 자기 data dir에만 산다
  (project-unit 격리). 두 사본의 등록 형태와 같은 event에 대한 답은 `tests/test_unattended_contract.py`가
  결속한다. 실측은
  `docs/research/unattended-dialogs-2026.md`.
- **검증자 계약 (횡단)** — 검증 agent의 차단력은 고정 좌표(ploop advisor=anchor, tx
  verify=change artifact)를 인용한 판정에만 있다. 좌표 없는 발견은 관찰이며, 관찰의 채택은
  실행 주체의 판단이다. 좌표 체계 없는 탐색에는 쓰기 권한도 차단 권한도 결합하지 않는다 —
  refine workflow는 표현 계층(정보 효율)만 만지고 behavior 변경은 소관 밖이다(그 home은
  mission+tx). 각 plugin의 prompt는 이 계약을 재서술 없이 시행만 한다.
- **규약 운반** — docs 표면 규약의 층별 배치와 fork 경계는 MEMORY.md 운반 절이 소유한다.

## 언어·prompt 정책 (repo 전역)

단일 **"한국어 기반, 영어 활용"** — 산문은 한국어, 식별자·경로·도구 이름·역할 명칭은 영어,
ASCII 다이어그램은 정렬을 위해 영어만. **언어는 독자가 정한다**: 소유자가 감사하는 산문 —
prompt 본문·정본 — 은 한국어, 사용자 대면 출력은 사용자 언어, 그 밖의 기계·UI lane —
상태 고지 notice, description metadata, statusMessage, hook이 조립하는 발신 message, runtime
위임 prompt — 는 영어다. root README만 한·영 쌍이고, plugins/tx/README.md는 정본 겸
marketplace 대면이라, INSTALL.md는 관문의 연장(설치 수행 agent 대상)이라 영어 단일본이다. plugin 특이사항은 소유 정본에 남는다(예: ploop의
hook 주입 message 조립).

## 결정 기록 (배제 — YAGNI/오컴)

- **upstream OpenSpec prompt 미설치** — engine·format만 채택하고 정책은 전량 자작한다. 근거와
  seam은 MEMORY의 OpenSpec 채택 경계.
- **별도 session 자동화(claude -p) 기각** — 정식 subagent 경로만 사용한다(구독 안전).
  근거는 ploop 정본.
- **ADR·사실 DB·문서 index 기각** — 결정 기록은 각 정본의 배제·결정 section, 측정은 조사 기록,
  회상은 grep. 근거는 MEMORY의 docs 표면 규약.
- **bootstrap 예외 1회** — 기억 architecture를 완성한 transaction 자신은 자신이 설치한
  기계(plan·verify·docs gate)보다 앞서, change artifact 없이 병합되었다(2026-07).
  이후 구조 변경의 예외는 0이다.
- **marketplace auto-update 비채택** — 자동 update는 mission 중간의 새 session에 plugin을 무인
  swap해 anchor에 정박된 loop의 행동을 운영자 모르게 바꾼다. (이 비채택은 kit이 쓰는 entry의 것이다: 조직이
  managed settings의 `extraKnownMarketplaces`에 이 marketplace를 올리면 그 entry가 project의 것을 대신하고,
  managed entry는 2026-11-30부터 기본이 auto-update다 — 2.1.331.) version-up의 alert-only가
  도구 교체를 인간 몫으로 유지한다. uv 부재 안내도 같은 곳으로 중앙화한다 — wrapper들의 차단
  message는 기능적 사실만 나른다.
- **update는 사람에게 한마디, agent에게 한 덩어리의 일이다.** release는 네 자리의 기대를 바꾼다 — plugin
  code, machine의 도구, repository의 settings와 seed 산출물, 기억의 형태 — 그리고 plugin만 올리면 나머지는
  그대로 남는다(2026-12: 요구 하나가 공급 없이 나가, head를 자동 추종하던 소비자의 loop가 전부 멈췄다).
  그래서 따라잡는 일을 하나로 묶는다. 결정론적인 부분은 전부 init이다: Claude Code의 release 확인,
  machine의 모든 설치본의 update, 빠진 것의 install, 도구, settings. 판단이 드는
  부분 — init의 note, 기억의 재형성, repository의 결정 — 은 agent가 INSTALL.md를 따라 한다; 그 문서는
  절차가 아니라 상태라서 설치와 update가 같은 것을 읽는다. **계기는 사실에서 나온다**: CLI가 machine의
  수렴을 마칠 때 그 machine이 수렴한 것 — plugin version들과 init이 settings에 쓰는 내용 — 을 machine에
  남기고, version-up이 session 시작에 둘을 댄다: session이 도는 plugin을 그 version에, 눈앞 checkout의
  settings를 그 내용에. 발행본보다 뒤이거나, 기록보다 plugin이 새롭거나, settings가 그 내용이 아니면 사람에게
  한 줄(`/version-up:update`)을 보이고 agent에게 같은 사실을 말로 건넨다 — 줄을 읽지 않는 사람도, 다른 언어를
  쓰는 사람도 agent에게서 듣고 동의만 하면 된다. **기록은 machine의 것이고 판정은 checkout의 settings에
  한다**: repository는 제 history로 수렴하고(settings는 git으로 온다) machine이 따로 가질 것은 도구와 plugin뿐이다
  — 그래서 수렴한 repository의 새 clone과 worktree는 그 안에서 아무것도 돌리지 않아도 조용하고, 아무도 앉지
  않는 machine(checkout이 그대로여야 하는 fleet worker)은 repository에 쓰지 않는 `update`만으로 기록을 얻는다.
  init이 쓰는 내용은 한 곳(`settings.requirements`)에만 있고 기록이 그것을 data로 싣는다: plugin은 그 내용을
  모른 채 대고, 두 판정이 같음은 test가 묶는다. 앞선 두 형태는 틀렸다 — 시각을 대던 기록은 harness가
  directory마다 새로 만드는 설치본을 변화로 읽었고, checkout 경로에 묶은 version 기록은 수렴한 repository의 새
  clone마다 뒤처졌다고 말했다(팀을 clone으로 편성하는 소비자의 실측, 2026-12; fleet은 그 때문에 session마다
  `update`를 돌렸다). **수렴은 채택한 repository의
  것이다** — 제 settings가 kit의 plugin을 켠 repository. user scope의 plugin은 machine의 모든 session에
  닿으므로, 이 구분이 없으면 채택한 적 없는 repository마다 뒤처졌다고 말하고 init — 곧 채택 — 을 처방하게
  된다(version-up 0.6.0의 결함, 실측). 그런 자리에서 뒤처질 수 있는 것은 machine뿐이고 답은 `update`다:
  init에서 repository에 쓰는 몫(settings, project scope 설치)을 뺀 것.
  **init은 marketplace entry의 `source`만 쓴다** — 그 entry의 다른 key(host가 고른 `autoUpdate`)는 host의
  것이다: kit이 auto-update를 채택하지 않는다는 것은 쓰지 않는다는 뜻이지 지운다는 뜻이 아니다. **사람의 말 없이는 아무것도 바뀌지
  않는다**(auto-update 비채택과 같은 이유): session 시작에 plugin과 도구를 고치는 hook은 도는 환경을
  운영자 모르게 바꾼다 — 무인 run의 agent는 그대로 두고 보고한다(없는 plugin을 채우는 것은 다음
  결정이 맡는다). **init의 plugin update는 machine 전체다**: catalog가 machine의 것이어서, 한 repository의 수렴이 그것을 최신화하면 다른 repository의 옛
  설치본이 load에 실패한다(실측: 이름이 바뀐 dependency). settings·seed·기억은 repository마다의 것이라
  각자의 수렴이 맡고, 그 session 시작이 알린다. 종전의 init은 `claude plugin update`를 쓰지 않았다(scope를
  못 찾고 실패에도 exit 0이었다) — 2.1.335에서 `--scope`·`--json`·exit code를 실측하고 뒤집었다. **순서가
  안전이다**: Claude Code가 plugin이 도는 release보다 낮으면 catalog를 건드리지 않는다 — 올릴 수 없는
  설치본만 load 불가로 남기 때문이다. uv의 낡음도 init이 본다 — kit의 Python 하한을 pre-release로만 아는
  uv는 그 pre-release 위에서 전부를 돌린다. **발행이 끝난 이름은 marketplace가
  말한다**: 이름이 바뀐 plugin(version-up은 2026-12까지 version-up-alert였다)의 옛 설치본은 남아서 매 session
  load에 실패한다. manifest의 `renames`가 그 이름을 `null`로 적으면 catalog를 받은 machine마다 harness가 그
  key를 settings의 모든 scope에서 걷고 옛 설치본을 끈다 — init이 닿지 않는 repository에서도(실측 2026-12,
  2.1.335). 처음에는 init이 이름으로 uninstall했다(자기 repository와 user scope에서만 닿았다); `renames`의
  이름 잇기(옛→새)는 같은 날 재고 기각했었다 — 새 plugin이 설치되지 않는다. `null`은 설치를 기대하지 않아
  그 틈이 없고, 새 이름은 올라간 dependent의 dependency로 들어온다. 남는 것은 꺼진 사본 하나다:
  `forceRemoveDeletedPlugins`는 그것도 지우지만 켜지 않는다 — 마지막 scope의 uninstall은 plugin의 data
  directory를 지우므로, catalog의 실수 한 번이 사용자 machine에서 loop의 기억을 지우게 된다. 옛 이름을 빈
  plugin으로 남기지 않는다(owner 결정) — 그것이 legacy이고, 올리는 것은 쓰는 쪽의 일이다; kit의 몫은 그 일이
  한마디로 되게 하는 것이다.
- **checkout은 제 plugin을 스스로 갖춘다 (2026-12)** — repository의 settings는 plugin을 켤 뿐 설치하지 않고,
  harness는 그 틈을 더는 메우지 않는다(2.1.349): 새 clone의 첫 session은 tx의 gate 없이 쓰고, `claude -p`는 그것을
  말하지도 않는다. 그때 돌 수 있는 kit의 것은 commit된 settings뿐이어서 init이 거기에 `SessionStart` hook 하나를
  둔다 — 그 settings가 켰는데 이 checkout에 없는 것을 설치하고, harness가 그 session에 싣는다. **채우기만 하고
  옮기지 않는다**: 없는 plugin에는 바뀔 환경이 없고, 사람의 말은 채택과 folder 신뢰로 이미 있었다. catalog를
  최신화하지 않는 것이 그 경계다 — 새 clone은 machine이 수렴한 version을 받고, 더 새 것은 version-up이 평소처럼
  말한다. 기대는 것은 `claude`와 POSIX 도구뿐이라 uv 없는 machine에서도 version-up이 실려 그 부재를 말한다. CI와 cloud
  session은 매번 새 machine이라 뺀다: 설치가 실행마다의 비용이 되고, kit 없이 돌던 환경이 소비자 모르게 바뀐다. 기각:
  알리기만 하는 hook(첫 session이 여전히 gate 없이 시작한다), init의 user scope 설치(첫 clone을 고치지 못하고, 채택하지
  않은 모든 repository의 session에 version-up을 싣고, 사용자 settings를 쓴다), plugin을 repository에 싣기(소비자의
  history가 kit의 사본을 진다). 계약 `openspec/specs/checkout-plugins/spec.md`, 실측
  `docs/research/project-plugins-first-session-2026.md`.
- **init은 permission mode를 쓰지 않는다 (2026-09 실측)** — harness는 project·local settings의
  `bypassPermissions`·`auto`를 무시하고, 그 무시된 값이 user scope mode를 가린다 — `bypassPermissions`는
  session을 Manual로, `auto`는 built-in default로 떨어뜨린다(2.1.283 — "only policy/user/flag settings
  may grant bypass mode"). mode는 운영자가 CLI
  flag나 user settings로 주고 무인 run이 시작 시점에 검사한다(무인 계약). init은 이전 init이 쓴 무효
  값을 걷는다.
- **Claude Code 하위 호환 비목표 (auto-update 전제)** — 배포는 출시 시점의 최신 Claude Code만
  대상으로 하고, 사용자의 Claude Code는 auto-update된다고 전제한다. plugin은 harness 버전을
  탐지·분기하지 않는다 — 버전 guard는 존재하지 않는 사용자를 위한 복잡도다. (settings/env
  상태의 assertion — ploop 결정 18 — 은 버전이 아니라 구성의 문제라 이 배제 밖이다.) 전제는
  manifest가 싣는다: 네 plugin의 `engines`가 같은 Claude Code 범위 — 검증이 이뤄진 버전 이상 — 를
  말하고, harness는 범위 밖의 client에 그 release를 설치·load하지 않는다(맞는 마지막 release에 머문다).
  같은 release에 생긴 `network.hosts`는 싣지 않는다: 강제도 소비자도 없는 선언이고, plugin이 부르는 도구(uv·gh·
  npx)가 닿는 host를 plugin이 보증할 수 없다.
- **refine:integrity 삭제 (2026-08 실측)** — hazard 탐색-흡수 workflow는 표현이 아니라
  behavior를 변경하며 발산한다: 발견-극대화 구조(loop-until-dry sweep · critic의 hazard
  보완 · 수정마다 코드+test 순증)가 run 단위로도 재귀하고, undefined behavior의 상당수는
  사실상 하중을 받는 de-facto 계약이라(production repo에서 통합 test 40% 파손) 도달가능성
  분석만으로는 결함과 구분할 수 없다. guardrail로 살릴 수 없다 — "behavior 보존" 제약은
  verdict 전부를 금지해 workflow의 목적 자체를 소멸시킨다. 경계 강화의 home은 mission+tx다.
  refine workflow의 입장 시험은 검증자 계약(접면 계약 절)이 소유한다.
- **refine fan-out은 폭 4의 lane이다 (2026-12)** — 한 stage의 독립 agent(영역별 sweep·비판·반박·
  계획 검수)만 동시에 돌고, tree를 고치는 Apply는 직렬이다. 직렬화(2026-07)의 두 전제가 소멸했다:
  usage limit에 닿은 workflow agent는 실패 대신 기다렸다 이어가고, 폭은 runtime 상한(16) 아래에서
  script가 lane 수로 묶는다. 폭이 4인 근거 — 5시간 한도가 남은 plan에서 폭은 총량이 아니라 소진
  시점만 바꾸고, Apply가 직렬이라 그 이상은 run 전체를 그만큼 줄이지 못한다. 실측은
  `docs/research/claude-usage-limits-2026.md`.
- **refine workflow는 skill이 발사한다 — plugin의 `workflows/` 자리를 쓰지 않는다 (2026-12)** — plugin이
  workflow script를 싣는 공식 자리(`workflows/` → `/plugin:name`)가 생겼다. 쓰지 않는다: run에 앞선 준비 —
  repomix runner의 해석, Agora workspace의 개설 — 는 결정론적 code이고 workflow script는 filesystem·shell에
  닿지 못해, 그 자리로 옮기면 준비가 agent의 일이 된다. 거기 놓인 script는 사용자가 직접 부르는 command도
  되어 준비와 무인 표시를 건너뛴다. skill의 hook(그 skill이 불린 session에만 사는 hook)으로 무인 표시를
  대신하는 길은 compaction·resume 너머의 수명을 실측하지 않아 들이지 않았다.
- **tx의 닫힘은 land 아니면 park다 (2026-12)** — 이어진 transaction마다 무거운 CI가 도는 비용을 줄이되
  tx라는 무결성 경계는 그대로 둔다. 닫힌 transaction은 draft PR로 park되고 다음 것이 그 위에서 열리며, 그
  series는 GitHub stack으로 한 번에 land한다 — transaction마다 PR 하나·squash commit 하나, gate된 check는
  top에서 한 번. 가벼운 변경의 생략은 path 규칙이 아니라 transaction의 판단(`tx-light` label)이다: 주석도
  docs 표면이라 결정론적 술어가 없다(owner 결정). 기각: merge queue(organization repo 전용이고 run 수를 줄이지
  않는다), 판정 전용 gate job(run마다 runner 분). gate가 repository에 닿는 길은 설치 상태다: 비용이 드는
  job에 gate를 둘지는 그 repository 사용자의 결정으로 INSTALL.md에 있고, 설치·update하는 agent가 묻는다 —
  그 물음이 없으면 장치는 있고 절감은 없다(처음에는 사람이 손으로 달 일로 남겼다). 계약
  `openspec/specs/tx-stack/spec.md`, gate `plugins/tx/references/ci-gate.md`, 실측
  `docs/research/github-stacked-pr-2026.md`.
- **소급 capability spec 전사 기각** — 기존 plugin behavior를 코드에서 spec으로 옮겨 적는
  것은 불변식 3이 막는 changelog 퇴화이자 결정 시점 provenance의 조작이다(verify는 change의
  delta를 읽지 main spec을 읽지 않는다). `openspec/specs/`는 첫 진짜 behavior delta의
  ADDED에서 유기적으로 태어난다.
