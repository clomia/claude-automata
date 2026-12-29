# ploop — architecture

ploop은 **advisor loop** — main이 anchor를 향해 자율 항해하고, 독립 advisor가 mission 완수를
판정하는 자율 loop — 를 Claude Code의 subagent 위에서 구현한 plugin이다. 통합 지점은 Stop
hook이고, loop의 main 역할은 session agent 자신이다. advisor는 **완수 gate**다: loop는
advisor의 완수 인증으로만 수렴 종료하며, 매 정지의 안전 기계(directive 주입·flight
recorder·heartbeat·background gate)는 상시 무료로 돌고 advisor는 소집될 때만 과금된다.
anchor가 제 끝을 선언하면(frontmatter `end: own`) 인증할 것이 없어, loop는 정지를 붙들기만 하고
감사하지 않는다(결정 26) — 쉼까지 선언하면(`rest: own`) 일 뒤에 한 번 묻고, 깨울 것이 살아 있는 동안 쉬게
둔다(결정 30). **ploop은 무인 전용이다** — 사람이 개입할 작업은 바닐라 session의
몫이라, loop를 launch한 session에는 끝까지 사람이 없다는 전제로 dialog를 스스로 답한다(결정 25).

---

## Glossary

- **advisor loop** — hook이 매 정지에 directive를 주입하고, main이 판단한 시점에 advisor가
  완수를 감사하는 자율 loop. 이 plugin(`ploop`)이 그것을 구현한다.
- **main** — advisor loop의 main 역할을 하는 session agent(depth 0). anchor를 소유하는
  orchestrator로서 작업을 agent에 위임·검증하고, 완수 판단 시(또는 독립 감사가 필요할 때)
  advisor를 소집한다.
- **directive** — advisor loop의 매 armed 정지에 주입되는 상비 지침: 끝난 round의 narrator 호출(무조건) +
  anchor 대조 자기감사 + advisor 호출 구문(조건부 — 소집은 main의 판단). 호출 구문은 hook이
  verbatim으로 조립한다.
- **hold** — 제 끝을 선언한 anchor의 loop가 매 armed 정지에 directive 대신 받는 것: directive에서
  narrator·advisor에 속한 것을 걷어낸 나머지 — anchor 대조 자기감사, 남은 일이 없으면 anchor가 말하는
  다음, memory와 candidates 주소(결정 26).
- **쉼(rest)** — 쉼을 선언한 loop가 armed인 채, 깨울 것이 turn을 열 때까지 request 없이 있는 것(결정 30).
  background를 기다리는 정지(결정 16)와 다르다 — 거기에는 돌아올 일이 있고 heartbeat가 곁에 있다.
- **round** — 정지와 정지 사이의 시간 구간. advisor 호출과 무관하게 매 정지 전진하며,
  narrator가 각 round의 slice를 서사화해 loop.log(flight recorder)에 쌓는다.
- **memory** — main이 loop가 잃으면 안 되는 것(상태·전략·발견·도구·자료)을 두는
  자리. ploop의 directory(`{session}_memory/`)이거나 anchor가 이름 지은 곳이다(`memory:`). compaction과 재부팅을 넘어 남고,
  형태는 main이 정한다(결정 27).
- **candidates** — main이 승격 대기 사실·용어 후보를 측정 방법과 함께 축적하는 memory 안의
  파일(승격 대기열). 승격 아니면 폐기가 대기열의 존재 이유다.
- **anchor** — main을 anchor에 붙들어 매는 SSoT. transcript 바깥 외부 파일(`{session}_anchor.md`)에
  보존된다. launch가 쓰고 rebalance만 개정한다(결정 29).
- **rebalance** — 사람이 부르는 loop의 중간 점검. main이 지나온 길·나아갈 길·전략·anchor의 방향을
  기록에서 검토하고, 그 turn에 한해 anchor를 개정할 수 있다(결정 29).
- **advice** — advisor의 **완수 감사 보고**: anchor 좌표를 인용한 미달·누락·미검증의 list,
  또는 종결 token(완수 인증·기한 종결 — 각자의 정직한 사유를 나른다). audit-history
  (advice_history)에 누적되어 반박된 항목이 재지적되지 않는다.
- **docent** — loop 기록을 소유자에게 해설하는 read-only 질의 표면. loop와 별도 session에서 돌며
  loop 기계와 접점이 없다(세 표면 절).

main은 advisor loop와 anchor 재주입으로 anchor에 **정박한다(anchored)** — 자기 확신으로
표류(drift)하지도, compaction으로 anchor를 잃지도 않는다. 종료 권한은 3분할이다: **완수
인증은 advisor 독점, 비상 정지는 main의 침묵 2회(인증 없음 — 결정 14), pause는 운영자의
`/ploop:off`**. 제 끝을 선언한 anchor의 loop에는 앞의 둘이 없다 — 끝은 anchor 자신의 것이고 pause만
운영자의 것이다(결정 26).

---

## 세 표면

ploop의 사용자 대면은 세 표면으로 격리된다. 각 표면은 다른 session에서 돌고, loop 상태의 변이는
loop 표면만 소유한다.

| 표면 | 구성 | loop 상태 |
|---|---|---|
| **define** | define-mission·define-purpose — anchor를 정의하는 사용자 대화 | 접점 없음 — 산출물은 repo의 anchor 초안(수동 핸드오프) |
| **loop** | launch·off·on + hooks + advisor·narrator — 작업 본선, 무인 | 단독 소유 (hook이 쓴다) |
| **docent** | docent skill + resolver — launch 이후 사용자 질의 응답 | read-only (hook 0개·쓰기 0개) |

격리의 근거는 두 갈래로 수렴한다. **context 순수성**: launch 후 사용자 개입의 다수는 질의인데,
질의가 loop session에 들어가면 지휘와 Q&A가 섞이고 그 오염이 narration→advisor 입력→loop.log까지
전파된다. 정작 main은 지난 round를 잊으므로(작업기억) 질의의 정답은 main이 아니라 기록에 있다 —
기록의 독자는 hook(log)·advisor(입력)에 이어 docent(질의 응답)가 세 번째다. **보안**: docent
session이 오염되어도 loop로의 쓰기 경로가 존재하지 않는다 — 개입은 인간 전용 경로(loop session
직접 지시·`/ploop:off`)로만 들어간다.

---

## 왜 subagent인가 — 그리고 depth pin

Stop hook 안에서 `claude -p`를 spawn하는 가장 단순한 방법은 `--no-session-persistence`로 **별도의 임시
session**을 만드는 자동화 pattern이라, Claude Pro/Max 구독 약관상 계정 정지 위험을 부른다(실제 차단 이력) —
API 요금제 전용이 된다. 반면 `Agent` tool subagent는 **모든 요금제에서 지원되는 정식 기능**이다(main
session과 quota 공유). ploop은 이 정식 경로 위에서 돈다 — main이 narrator와 advisor를 각각 depth 1로
직접 호출하고, advisor는 아무도 spawn하지 않아 **loop 기계 자체는 nesting을 요구하지 않는다.**

**nested subagent depth pin은 loop 기계가 아니라 orchestration 환경 계약이다.** launch rules는 작업의
Agent 위임을 세우고, mission worker들은 검증 sub-agent를 다시 spawn하는 tree로 돈다 — 그 깊이가
harness default에 좌우되면 mission 도중의 auto-update가 위임 구조를 조용히 바꾼다. 실제로 default는
세 release에서 세 번 바뀌었다: 5(2.1.172 도입) → **1**(2.1.217 기본 차단) → **3**(2.1.219 상향, 공식
문서 확인 2026-08). `claude-automata init`이 `.claude/settings.json`의 `env`에
`CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH="5"`를 provision해 표류를 pin하고(init 소관 — ploop은
settings.json을 건드리지 않는다, 결정 12), `/ploop:launch`의 prerequisite assertion이 그 값 `<5`면
(다른 요구와 함께) loop을 arm하지 않고 교정을 안내한다(결정 18).

---

## Agent Tree

`main`은 사용자와 대화하는 session(depth 0)이자 advisor loop의 수행자다. narrator·advisor는 둘 다
main이 직접 호출하는 depth-1 subagent다 — narrator는 매 round의 flight recorder, advisor는 소집될
때만 도는 완수 auditor. 방대한 round transcript는 narrator에서 소비·압축되고, advisor는 축적된
narration(loop.log)을 읽는다.

```
main      depth 0  session     full tools    loop main: runs the anchor
   |  Agent(narrator)  every round   <- directive step 1
   |------> narrator  depth 1  Read Write   round slice file -> narration.md
   |  Agent(advisor)   on demand     <- directive step 3 (main's judgment)
   '------> advisor   depth 1  read-only+Write   audits state vs anchor -> advice.md
```

| Tier | 도구 (allowlist) | model | effort |
|---|---|---|---|
| **main** | 전체 (session) | `opus[1m]` 권장 | inherit |
| **advisor** | 전체 − `Bash·Edit·NotebookEdit·Artifact·Agent` (`Write`는 보고 출력용) | `opus[1m]` | high |
| **narrator** | `Read` · `Write` (narration 출력용) | `sonnet[1m]` | medium |

- **advisor는 `Write`로 감사 보고(또는 종결 token)만 쓰고 나머지 부작용 도구는 막혀 있다
  (`disallowedTools: Bash, Edit, NotebookEdit, Artifact, Agent`).** subagent의 최종 message는
  customizing 불가라 추론 prose가 섞이므로(harness 한계), 보고를 `advice.md`(비보호 system temp —
  보호된 `~/.claude` 하위인 `CLAUDE_PLUGIN_DATA`는 auto mode Write가 classifier에 막힌다)에 Write해
  chat channel과 격리한다. `Bash` 차단은 임의 부작용(`rm`·test 실행) 방지고, `Agent` 차단은 그 금지의
  proxy 우회(Bash 가진 worker 위임)를 막는 봉인이다 — **감사는 증거를 요구하지 생산하지 않는다.**
  `Write`만 좁게 연 것은 보고 channel을 위한 의식적 완화다(전제: bypass 권한 mode — 결정 18). 남은
  read-only 도구(`Read·Glob·Grep·Web*`)로 상태를 실측한다.
- **narrator는 `Read`·`Write`만 가진 leaf.** hook이 잘라 준 round slice(`round.jsonl`)를 통째로 읽어
  해석하고(hook 측 parsing 없음), narration을 `narration.md`(advisor와 동일 temp channel)에 쓴다 —
  hook이 loop.log에 append하고, advisor가 최신분을 분석 입력으로 읽는다.
- tree가 depth 1에서 닫히므로 depth pin(§왜 subagent인가)은 전량 mission worker들의 몫이다.

---

## 핵심 loop

```
main round N work ── stops
   |
   |  <-- Stop hook (active gate, background empty)
   |        anchor `end: own` -> exit 2 + stderr: the hold (nothing below runs)
   |          `rest: own`, a waker alive -> exit 0 (rests; work is asked about
   |          after 4 min of silence), unless nothing was done since launch
   |        advisor in flight -> exit 0 (its SubagentStop resumes the loop)
   |        read narration.md (round N-1)  -> append [[ Round N-1 ]] to loop.log
   |        read advice.md (a verdict only with provenance:
   |                        token consumed OR advisor stop observed):
   |          report                    -> append [[ Audit K ]], history += report
   |          completion/deadline token -> log report minus token lines,
   |                                       END converged (its honest cause)
   |          provenance, no report     -> MALFUNCTION: anomalies++, RETRY notice
   |          no provenance (any file here is not the advisor's -> ignored):
   |            tool batch since the arm -> WORKING stop: anomalies = 0 (normal)
   |            none                     -> BARE stop: anomalies++, DECLINE notice
   |        anomalies >= 2 -> END with honest cause (resumable via /ploop:on)
   |        cut slice [round_start..end] -> round.jsonl, round++, re-arm token
   |        exit 2 + stderr: standing directive
   v
main round N+1:
   1. Agent(narrator)  round.jsonl -> narration.md      [flight recorder]
   2. re-read anchor; work remains -> keep working
   3. mission complete, or audit wanted -> Agent(advisor)
        advisor reads: anchor + loop.log + narration.md
                       + audit-history + instructions -> measures the state
        -> Write to advice.md: findings report | ending token
   4. read advice.md: observations, not orders
      -> judge each against the anchor; act or rebut
   ── stops (loop)
```

수렴 종료는 의미론적 판단만 인정한다: advisor가 `advice.md`에 **종결 token을 Write할 때만** 수렴
종료다(`phase`→`converged` + `active` 정리) — 완수 인증과 deadline 경과의 기한 종결은 별도
token이라 종료 사유가 위장되지 않는다(결정 20). advisor가 돌고도 파일이 없으면 **오작동**이다 — 정상
advisor는 완수조차 token Write로 표현하므로 안 쓴 것은 판정이 아니다(RETRY notice로 재소집).
directive가 응답되지 않은 **bare 정지**(token 잔존 + tool 활동 없는 round — main의 침묵 또는
사용자가 끊은 turn)는 **권한 분할**을 고지하며 재주입한다: 완수 인증권은 advisor에게 있고, **이
notice가 침묵 비상구를 공개하는 유일한 지점이다** — 한 번 무시된 뒤의 두 번째 침묵은 정보를 가진
신호여야 하기 때문이며, 평시 directive는 감사만을 보이는 출구로 유지해 과신 main의 우회를 광고하지
않는다. **working 정지(작업하고 멈춤)는 anomaly가 아니다** — 완수 gate 아래의 정상 항해이며
directive가 다시 설 뿐이다. 오작동·bare 모두 **연속 2회**면 정직한 사유 — 완수 인증 없는 비상
종료 — 로 닫는다(anomaly cap — 결정 14). **숫자 round 상한은 없다** — audit-history·loop.log는
파일이라 context를 차지하지 않고 advisor는 매 소집 stateless하게 reset되므로, 수렴은 "모든
요구사항이 충족됐는가"라는 anchor 좌표 판정에 맡긴다.

**모든 자동 종료 경로(advisor 종결 token + malfunction·bare failsafe)는 main에게 정직한 사유와 함께
종료 notice를 보낸다**(`format_end_notice`) — loop.log가 존재하면(launch부터 존재한다) recap 지시를
덧붙인다. 자연 종료는 종료 정지를 한 번 더 막아(exit 2) notice를 주입하고, 그 다음 정지는 `active`가
없어 통과한다. **이 자동 종료 동작은 노출 계약이라 불변이다.** 끝내기와 별개로 사용자는 `/ploop:off`로
일시정지·`/ploop:on`으로 재개하며(아래 활성화 lifecycle), off는 종료가 아니라 종료 notice를 보내지
않는다.

Stop hook은 main session 정지마다 fire하므로 `active` marker가 gate한다. advisor·narrator의 정지는
`SubagentStop`이라 이 Stop hook에 잡히지 않는다 — 재귀 guard가 필요 없다.

---

## context 경제 — 상시 안전, 호출제 메타인지

main의 context에 더해지는 것은 **① 짧은 stderr directive + ② round당 narrator relay 1회 + ③ 소집
round의 `advice.md` 읽기 + ④ 종료 시 1회의 log 요약 turn**뿐이다. round slice 해석은 narrator(depth
1)의 context에서, 상태 실측·log·audit-history 읽기는 advisor(depth 1)의 context에서 소비돼 main에
닿지 않는다 — slice가 커도(대량 작업 round) 그 비용은 narrator에 격리되고 요약된 narration만
loop.log로 흐른다. **narration의 축적이 감사 입력을 bound한다**: 며칠짜리 mission도 advisor는 원본
transcript가 아니라 압축된 flight record를 읽는다. per-round advisor 구독(매 정지 opus-max)은
한계효용이 체감하며 정액을 물리던 구조라 폐지됐다 — 감사는 필요할 때와 완수 심사에만 과금된다.

---

## 상태와 anchor 보존

상태는 사용자 repo 바깥에 둔다(repo 비오염) — 대부분 `CLAUDE_PLUGIN_DATA`, advice·narration 둘만 비보호
system temp(위 근거). 한 session에 하나의 anchor를 가정해 `session_id`로 keying한다.

| 파일 | 작성자 | 내용 |
|---|---|---|
| `{session}_anchor.md` | launch hook (UserPromptExpansion) · `amend-anchor`(결정 29) | anchor 정의 (외부 보존 anchor) · frontmatter가 deadline(결정 20)과 loop의 종류(`end: own` — 결정 26, `rest: own` — 결정 30)를 싣는다 · 존재 = 무인 session(결정 25) — 아무도 지우지 않는다 |
| `{session}_active` | launch hook 생성 · hook 삭제 | 활성화 marker (Stop gate) |
| `{session}_loop.json` | hook | 5field — `advice_history`(감사 기록, 길이=audit ordinal) · `round_start_line`(slice cut offset) · `anomalies`(연속 이상 counter — audit·working 정지에 0 reset) · `phase`(`fresh` 갓 launch/resume·판정 스킵 → `advising` round 진행 → `converged` 완수 인증·`/ploop:on` 거부) · `round`(진행 중 round ordinal — 매 arm 전진). `{**ledger, ...}` 병합이라 미언급 field 보존(preserve-by-default) |
| `{session}_round.jsonl` | hook | 이번 round transcript slice `[round_start..end]` (narrator가 통째로 분석) — line cut이라 message parsing 없음 |
| `{session}_advice_history.md` | hook | advisor 입력의 audit-history (XML `<audit-N>`) |
| `advice.md` (temp) | advisor (`Write`) | 감사 보고 또는 종결 token (유일 channel) — 비보호 temp라 auto mode Write 승인 · main·hook이 읽음 · prose 격리 |
| `narration.md` (temp) | narrator (`Write`) | round 서사 (advice와 동일 channel) — main이 매 round 직접 생산 지시 · hook이 loop.log로 append · advisor가 최신분을 분석 입력으로 읽음 |
| `{session}_memory/` | main · worker | loop의 memory — 형태는 쓰는 쪽이 정한다(문서·코드·자료·query할 수 있는 저장소) · launch가 만들고(이전 anchor가 남긴 것은 그대로) 아무도 지우지 않는다 · 주소는 candidates와 같은 경로로 배달된다 · anchor가 `memory:`로 다른 곳을 이름 지으면 main의 것은 그곳이다(결정 27) |
| `{session}_memory/candidates.md` | main | 승격 대기열 (자유 형식) — launch가 경로를 최초 배달·compaction 재정박이 재공급·directive(제 끝을 선언한 anchor의 loop에선 hold)가 매 정지 재안내 · 비어있지 않으면 advisor 입력에 조건부 1행 · 기계는 지우지 않는다 · 종료 notice가 잔량 drain을 지시 |
| `{session}_loop.log` | hook | flight recorder — `[[ Round N ]]` 서사(한 정지 지연)·`[[ Audit K ]]` 보고 전문·`[[ Stall ]]` 사람을 기다린 dialog(결정 25)·`[[ Anchor amended ]]` 개정된 anchor 전문(결정 29)의 시간순 append · launch가 `[[ ANCHOR ]]` 원문으로 새로 시작 · advisor의 action-history 입력이자 종료 요약·docent의 소스 |
| `{session}_advisor_token` | hook | round당 audit 1회 인가 token (Stop set · PreToolUse 소비) |
| `{session}_advisor_running` | hook | advisor in-flight marker (PreToolUse set · SubagentStop clear) |
| `{session}_advisor_stopped` | hook | verdict provenance 제2 소스 — advisor 종료 관측 (SubagentStop touch · arm/`/ploop:on` clear) |
| `{session}_amend_token` | hook (UserPromptExpansion `ploop:rebalance`) | 열린 rebalance — anchor를 개정할 권한. 개정이 쓰거나 turn을 끝내는 정지가 거둔다(결정 29) |
| `{session}_amended` | `amend-anchor` | anchor가 launch 이후 개정됐다는 marker — 재정박과 자기감사의 문구가 따른다. launch가 지움(결정 29) |
| `{session}_tool_batch` | hook (PostToolBatch) | main의 마지막 tool batch 시각(mtime) — 정지가 audit token의 mtime과 견줘 working과 bare를 가른다(결정 24) |
| `{session}_asked` | hook (Stop) | 쉼을 선언한 loop에 hold로 물었고 그 뒤로 main이 tool을 쓰지 않았다는 marker — main의 tool batch·`/ploop:on`·launch가 지움(결정 30) |
| `{session}_turn` | gauge | 마지막 정지 뒤로 main이 request를 보냈다는 표시 — 정지가 지움(결정 30) |
| `{session}_thresholds.json` | hook (SessionStart `compact`) | model별로 이 session에서 window가 일으킨 마지막 compaction이 가져간 context 크기 — 다음 compaction이 올 자리(결정 28) |
| `{session}_full` | gauge | main의 context가 compaction 지점의 몇 %인지, 70% 이상인 동안 — 그 아래의 request(gauge)·main의 compaction·launch가 지움(결정 31) |
| `{session}_compact` | `compact-at-rest` · hook (PostToolBatch) | main이 부른 compaction — 부른 batch가 끝나면 `due`, 그 뒤의 tool batch·쉴 수 없는 정지·다음 turn(gauge)·compaction·launch가 지움(결정 31) |
| `{session}_compacting_{agent}` | gauge · hook (PreCompact) | 그 agent(`main` 또는 subagent id)의 compaction이 가깝거나(gauge) 진행 중(PreCompact)이라는 표시 — 그 compaction의 끝과 launch가 지움(결정 28) |
| `{session}_briefed_{agent}` | hook (PostToolBatch) | 그 agent가 이번 cycle의 정비 지시를 받았다는 marker — 그 agent의 compaction과 launch가 지움(결정 28) |
| `{session}_heartbeat_nonce` | hook (heartbeat) | 마지막 armed turn 끝의 heartbeat nonce — timer는 자는 동안 1분마다, 그리고 fire에서 이 값을 본다: 다르면 자멸(더 새 turn 끝이 감시를 소유), 3h 내내 같으면 wake (launch가 지움) |

**loop 상태(advice_history·phase·anomalies·round_start_line·round)는 hook이 단독 소유한다.** advisor는
보고(또는 종결 token)를 `advice.md`에 Write만 하고, hook이 다음 정지에 그 파일을 읽어
`advice_history`에 append하거나 종결 token이면 `phase`를 `converged`로 옮긴다. in-flight guard를 통과한
시점이라 advisor는 이미 종료했으므로 **provenance + `advice.md` 부재 = 오작동**이다(종결도 token
Write를 요구). **verdict는 provenance를 전제한다** — directive가 report 경로를 노출하므로
provenance 없는 round의 `advice.md`는 advisor의 것이 아니고(자기인증·위조 차단) 무시된 채 다음
arm이 지운다. provenance의 소스는 독립 2원이다: PreToolUse의 token 소비, 또는 SubagentStop의
advisor 종료 관측(`advisor_stopped`) — 한 hook의 표류가 정당한 verdict 전부를 위조로 오판해
loop를 닫을 수 없게 만드는 일이 없다. 둘 다 없는 부재는 소집이 없던 정상 round다(working/bare
판정은 핵심 loop 절). 종결 token은 **단독 줄로만** 기계 신호다 — 산문 속 언급은 verdict가 아니고
(instruction이 두 문자열을 가르치므로 보고가 정당하게 인용할 수 있다), expiry를 먼저 검사해 이중
token의 모호가 완수 인증으로 격상되지 않으며, 종결 보고의 산문(기한 종결의 미달 요약 포함)은
token 줄을 제거한 최종 Audit entry로 log에 영속된 뒤에 loop가 닫힌다.
main도 같은 `advice.md`를 읽어 그 보고를 판단하므로 이 파일이 보고/완수의 유일 channel이자 main·hook
공통 소스다 — 단일 작성자(hook)가 ledger를 소유해 race가 없다.

**활성화 lifecycle.** `active` marker가 loop를 gate한다.

1. **`/ploop:launch`** (UserPromptExpansion) — 직전 anchor의 round 상태를 reset하고 `anchor.md`·`active`를
   쓴다. main이 anchor의 지휘(위임·검증)를 시작한다. `active`가 이미 있거나(중복 launch — 진행 중인 anchor를
   덮어쓰고 in-flight advisor를 고아로 만든다) `anchor`가 비어 있거나(arm되지 않은 유령 loop) frontmatter
   `end:`·`rest:`를 읽지 못하면(결정 26·30) 확장을 **차단**한다(`decision: block`) — 상태를
   건드리지 않아 돌던 loop가 무사하다.
2. **prompt 제출은 event가 아니다** — prompt 경로에 command hook이 없다(결정 15). 타이핑된 turn·task-notification·
   scheduled wakeup·ESC 어느 것도 loop 상태를 건드리지 않고, armed loop는 다음 정지에서 재개된다.
3. **Stop 자동 종료** — advisor 완수 판정·anomaly failsafe 시 `active`를 지운다(위 핵심 loop). 제 끝을
   선언한 anchor의 loop에는 없다(결정 26).
4. **`/ploop:off`** (off_command) — loop를 **일시정지**한다: `active`만 지우고 round
   상태(ledger·audit-history·round_start_line)는 보존해 `/ploop:on`이 이어받게 한다. background advisor
   in-flight 중에도 무조건 멈추도록 `advisor_running`도 지운다. 종료가 아니라 종료 notice는 없다. `active`가
   없으면(미실행·이미 off) **차단**한다.
5. **`/ploop:on`** (on_command) — **범용 wake button**이다: stale handoff/gate transient(token·running·
   advice·narration)를 지우고 `phase`를 `fresh`로 정규화(token이 arm된 적 없는 round를 다음 정지가
   판정하지 않게)하고 이상 counter를 reset하되 audit-history·round_start_line·round는 병합이 보존한 뒤 `active`를 다시
   쓴다. off·anomaly failsafe·예외(ESC·API error·session limit)로 멈춘 stuck loop까지 무엇이든 깨운다(active여도
   차단하지 않는다). 재개 불가는 딱 둘 — `anchor.md`/`loop.log` 부재(재개할 loop 없음)와 `phase ==
   converged`(advisor 완수 인증 = 진짜 완료; 새 anchor를 launch) — 이때만 **차단**한다. arm하는 문이라
   launch의 prerequisite도 다시 검사한다(결정 18 — mode는 session 중에 바뀐다).

**anchor 정박은 세 겹이다.** 셋 다 anchor *text*의 보존·주입이다 — "흐려지면 anchor.md를 다시 읽어라"류
pointer는 두지 않는다(agent가 drift를 자각해야 작동하는데 goal drift는 점진적이라 자가감지되지 않는다).

1. **외부 보존(mechanism 1)** — launch hook이 anchor를 `anchor.md`에 기록한다. transcript와 독립이라 main이
   어떻게 compaction되든 원본이 보존된다. advisor가 감사마다 읽고, mechanism 2가 재주입 소스로 쓴다.
2. **launch skill 본문 re-inject** — `/ploop:launch` skill 본문은 `<ANCHOR>` 원문을 담고, skill
   본문은 auto-compact 후에도 re-inject되므로(skill당 앞 5,000token·합산 25,000token 예산) anchor handoff
   text가 main context에 남는다(main session은 custom system prompt를 못 받지만 skill re-inject가 그
   자리를 메운다).
3. **mechanism 2(SessionStart `compact` + additionalContext)** — compaction이 올리는 `SessionStart`를
   hook이 받아, armed loop면 **anchor 원문을 additionalContext로 요약 바로 뒤(recency)에 놓는다**
   (launch의 배달 — loop 종류의 notice·memory와 candidates 주소 — 가 anchor 앞에 동승, 결정 21·26·27). re-inject(2)는
   5,000token cap에 잘리고 원래 깊이에 남는 반면,
   이것은 compaction event마다 anchor 전문을 recency에 박는다(harness의 hook 출력 cap 안에서 — 수용한
   한계) — 실측(2026-09) `compact_boundary`
   → 요약 → `SessionStart:compact` → `hook_additional_context`, 다음 turn 전이다. **round에 묶지
   않는다**: 종전 형태(`PostCompact` marker를 다음 armed Stop의 directive가 소비)는 background gate에
   잠든 loop에서 그 Stop이 무기한 오지 않아 재주입도 무기한 미뤄졌다(11h·42 stop에 background가 빈
   정지 0회 — 2026-09 loop session 실측).

개정된 anchor(결정 29)에서는 2번이 옛 원문을 되싣는다. 그래서 3번이 개정본을 launch command의 text를
대체하는 것으로 밝혀 싣고, 매 정지의 자기감사가 anchor를 amended anchor라 부른다.

---

## Hooks

| Hook | Matcher | 시점 | 동작 |
|---|---|---|---|
| **UserPromptExpansion** | `ploop:rebalance` | slash command 확장(제출 전) | 사람이 중간 점검을 부른다: 점검 brief(기록의 경로·개정 call·focus)를 `additionalContext`로 배달하고 anchor 개정의 권한을 연다 — loop가 없거나 advisor가 종결한 anchor면 차단(결정 29) |
| **UserPromptExpansion** | `ploop:prepare-compact` | slash command 확장(제출 전) | 사람이 `/compact` 앞에 부른다: 정비 지시(작업 환경 정리 → memory 최신화)를 `additionalContext`로 배달 — loop를 launch한 적 없는 session이면 차단(결정 28) |
| **UserPromptExpansion** | `ploop:launch` · `ploop:off` · `ploop:on` | slash command 확장(제출 전) | launch: round reset + memory 생성 + `anchor`·`active` 기록 + loop 종류의 notice·memory와 candidates 경로를 `additionalContext`로 배달(결정 21·26·27) — `active` 존재·빈 `anchor`·읽지 못하는 `end:`·`rest:`·prerequisite(결정 18) 미충족이면 차단(배달 없음) · off: `active` 삭제(round 상태 보존, in-flight 무관) — 비활성이면 차단 · on: `phase`→`fresh` 정규화·counter reset(history 보존) + `active` 기록(stuck·active도 wake) — `anchor`/`loop.log` 부재·`converged`·prerequisite 미충족이면 차단 |
| **SessionStart** | `compact` | compaction 직후 | armed loop면 loop 종류의 notice·memory와 candidates 주소 + anchor 원문을 `additionalContext`로 재주입(mechanism 2) — subagent의 compaction(`agent_id`)에는 주입하지 않는다 · compact된 agent의 cycle을 닫는다: window가 일으킨 compaction이면 기준을 적고, 표시와 지시 marker를 지움(결정 28) · 비활성 session은 즉시 exit 0 |
| **SessionStart** | `compact` | compaction 직후 | **remember**: armed loop의 anchor가 file을 memory로 이름 지었으면 그 본문을 `additionalContext`로 놓는다(결정 27) — subagent의 compaction, directory, 이름 없는 anchor에는 무음 |
| **PreCompact** | (전체) | 요약 계산의 시작 (main·subagent) | **막지 않는다**(결정 28): armed loop면 stdout으로 요약에 loop memory를 알리고, window가 일으킨 compaction이면 그 agent에 표시를 남긴다 — loop agent·비활성 session은 무음 |
| **PostToolBatch** | (전체) | 한 tool batch 직후 (main·subagent) | armed loop에서: main의 batch면 tool-batch marker를 찍고(결정 24) `asked`를 지우고(결정 30) 부른 compaction을 `due`로 옮기거나 거두고(결정 31), agent가 기준에 6만 token 안으로 다가왔거나 compaction 표시가 서 있으면 정비 지시를 `additionalContext`로 cycle에 한 번 보낸다(결정 28) — armed 아닌 session은 runner가 uv 이전에 끝낸다 |
| **gauge** (hooks module) | `turn.step` | 한 request의 앞뒤 (main·subagent) | armed loop에서: 앞에서 main의 것이면 turn이 도는 표시를 남기고(정지가 거둔다 — 결정 30), 뒤에서 main의 context가 70% 이상이면 그 수치를 적고 아니면 거두며(결정 31), 그 agent의 context가 엔진의 compaction 지점 6만 token 안이면 표시를 남긴다(결정 28) — 관찰만 하고, 어긋나면 아무것도 남기지 않는다 |
| **gauge** (hooks module) | `turn.complete` | main의 turn이 답으로 끝난 직후 | armed loop에서: main이 부른 compaction이 `due`면 실행한다(결정 31) |
| **PreToolUse** | `Agent` | main이 Agent 호출 | `advisor` 호출이면 1회용 token 검사 → 허용(소비 + `advisor_running` set) 또는 `exit 2` deny(round당 audit 1회 rate limit) · 제 끝을 선언한 anchor의 armed loop면 advisor·narrator 모두 `exit 2` deny(결정 26) |
| **PreToolUse** | `EnterPlanMode` | plan mode 진입 시도 | **guard**(결정 25): 무인 session이면 진입 전 deny — 비무인 session은 무음 |
| **PermissionRequest** | (전체) | harness가 사람에게 물으려 할 때 | **guard**: 무인 session이면 tool별 사유로 deny(질문·plan 승인 포함) — 비무인 session은 무음 |
| **Elicitation** | (전체) | MCP server의 입력 요청 | **guard**: 무인 session이면 decline |
| **Notification** | 멈춤 5종 | 사람을 기다리는 대기 | **guard**: 무인 session이면 loop.log에 `[[ Stall ]]` 기록 |
| **Stop** | (전체) | main이 종료 시도 | 열린 rebalance를 닫는다(background를 기다리는 정지는 제외 — 결정 29) → active gate → **background gate**(`background_tasks`: subagent·workflow·running shell 조용히 대기, monitor·비running·그 외 통과) → `end: own`이면 hold로 `exit 2`(결정 26 — 쉼을 선언했고 쉴 수 있으면 `exit 0`, 결정 30) → **in-flight guard** → narration append → 판정(보고/token/오작동/working/bare) → `exit 2`+stderr(standing directive, 종료 시엔 종료 notice+log recap) 또는 `exit 0`(허용) |
| **Stop** | (전체, `asyncRewake`) | main이 종료 시도 | **heartbeat**(결정 19): armed loop면 arm이 nonce를 기록·handoff하고(쉴 수 있는 정지에서는 기록만, 일이 물음을 남겼으면 4분짜리 — 결정 30) wrapper sh 자신이 3h를 1분씩 자며 nonce가 바뀌면 그 자리에서 무음 자멸 — fire 시 nonce 최신·armed면 `exit 2`로 잠든 session을 깨워 background audit 지시, 아니면 무음 자멸. 비활성 session은 즉시 exit 0 |
| **StopFailure** | (전체, `asyncRewake`) | API 오류로 끝난 turn | **heartbeat**: 같은 arm — Stop이 오지 않는 끝에도 timer가 남는다(결정 19) |
| **SubagentStop** | (전체) | subagent 종료 | `advisor` 종료면 `advisor_running` clear (in-flight 추적) |

plugin agent는 `ploop:<agent>`로 scoped 등록돼 Agent 호출의 subagent_type이 그 이름을 쓴다. hook은
`bin/ploop-hook` shell wrapper를 거쳐 `uv`를 호출하고, wrapper가 uv 가용성을 먼저 확인해 실행 불가 시 graceful
degrade를 한 지점에서 일원화한다. hooks.json은 exec form(`command`+`args`)으로
wrapper를 호출한다 — 경로 placeholder가 shell tokenization을 거치지 않아 설치 경로에 공백이 있어도 hook이 죽지 않는다.

**Graceful degradation.** uv가 없거나 환경을 provision하지 못하면 wrapper가 launch·off·on expansion을
사유와 함께 차단하고(선언 없는 상태 변화 방지) 그 외 hook은 무음 exit 0이다 — session은 깨지지 않고, 안내는
모든 claude-automata plugin이 의존하는 version-up가 session 시작에 맡는다.

---

## 핵심 설계 결정

1. **loop main = session main agent.** advisor loop의 main 역할을 session agent(depth 0)가 맡고
   trigger는 Stop hook이다. advisor·narrator만 subagent로 격리해 구독 안전성을 얻는다 — anchor의
   지휘(orchestration)는 원래 main context에서 일어나므로 별도 operator subagent는 격리 이점 없이
   부채만 남겨 제거했다. main은 orchestrator다(launch rules가 세운다): 작업은 위임한 agent에서
   소비되고 main context에는 지휘만 남는다 — depth 0의 보장(SessionStart `compact` 확실 fire·동기
   Agent 호출·전체 hook 수명주기)이 작업이 아니라 지휘에 필요한 전부라 배치가 정확히 맞는다.
2. **hook은 directive, 실행은 Agent tool.** Claude Code hook은 stdout/stderr/exit code로만 통신해 tool call을
   fire하지 못하므로, Stop이 `exit 2`+stderr로 main에게 standing directive — narrator 호출(무조건)과
   advisor 호출(main의 판단) — 를 주입하고 main(LLM)이 Agent tool로 실행한다. 이 간접 한 단계가 ploop
   hook 설계의 본질이다. 호출 구문은 hook이 verbatim으로 조립하고, advisor 호출의 남용은 PreToolUse
   token gating(결정 9)이 round당 1회로 제한한다.
3. **loop 상태는 hook 단독 소유.** advisor는 보고(또는 종결 token)를 `advice.md`에 Write만 하고 hook이 그
   파일을 읽어 5field ledger를 기록한다(`{**ledger, ...}` 병합, 미언급 field 보존). `advice.md`가 유일 channel이라
   transcript를 scrape하지 않는다 — 단일 작성자라 동시성 문제가 없고 Agent tool_result 형식(메타
   envelope·prose) 의존이 통째로 사라진다.
4. **작업 transcript = main transcript, action-history는 narrator 위임 — cadence는 per-stop.** main이
   anchor를 소유·지휘하므로 action(위임·검증 포함)과 소집이 모두 main transcript에 있다. **hook은
   transcript를 parsing하지 않는다** — `round_start_line`(ledger 소유)부터 정지 시점까지를 순수 line
   cut으로 잘라 `round.jsonl`에 저장하고, main이 매 round narrator를 relay해 그 파일 전체를 해석·서술
   시킨다(directive step 1). 이 정지 시점엔 이번 정지의 directive가 아직 append되지 않았으므로
   `[round_start..end]`가 정확히 이번 round다. **per-stop cadence가 세 가지를 동시에 산다**: slice가
   항상 한 round라 거대-slice chunking 기계가 원천 불필요하고, loop.log가 실시간 flight recorder로
   유지되어 docent·종료 recap·감사 입력이 한 파일로 수렴하며, 사용자 steering·main의 반박이 narration을
   타고 다음 감사에 닿는 합의 지연이 종전과 동일한 1-stop이다. message 형식 의존이 없다는 성질은
   그대로다 — slice가 연속 구간이라 compaction 요약·steering이 그대로 담기고 경계 오인 잘림이
   구조적으로 불가능하다(실패 방향은 "넓게"). 사용자 지시는 anchor보다 상위 권위이므로 narrator가
   그대로 서술해 advisor에 전달하며, steering은 round를 reset하지 않는다. narrator relay 누락은
   anomaly가 아니라 degrade다("무서사 round" — 수용한 한계).
5. **활성화 gate + 의미론적 수렴(숫자 상한 없음) + 수동 pause/resume.** `/ploop:launch`가 `active`를 써야
   Stop이 loop를 돌고, 종료는 round 상한 없이 advisor 종결 token·anomaly failsafe로만 일어난다(audit-history가
   파일이라 context를 안 차지 — anchor도 동일). 이 자동 종료와 별개로 사용자는 `/ploop:off`로
   일시정지·`/ploop:on`으로 재개한다(위 활성화 lifecycle).
6. **anchor 정박 — mechanism 1 + 2.** 외부 보존(`anchor.md`)으로 원문이 디스크에 영속하고, compaction
   직후의 `SessionStart` hook이 anchor 원문을 additionalContext로 재주입한다(mechanism 2 — compaction
   event마다 무조건, round와 무관하게 text 주입). advisor도 감사마다 anchor를 읽어 anchor 좌표 판정을 내리므로
   main은 간접 정박되고, launch skill re-inject가 handoff text를 보존한다. "매 round
   pointer"는 이들과 중복이라 두지 않는다(irreducible).
7. **advisor 분석 입력은 5-section 순서.** advisor는 role·anchor·action-history·audit-history·instructions
   순서로 맥락을 쌓는다(판정 대상은 **"main agent"의 상태 vs anchor**). candidates 파일이 비어있지
   않으면 audit-history 다음에 그 경로 1행이 조건부로 붙는다 — 비어있음 판정은 hook 코드의 결정론이라
   standalone ploop(응고 계약 없는 사용)의 advisor 입력은 기억 domain을 모른 채로 남는다. hook이
   advisor를 직접 못 부르므로 같은 순서를 directive의 advisor 호출로 재현한다 — role은 system prompt,
   anchor·audit-history·instructions는 파일, action-history는 **loop.log(축적 서사) 다음 narration.md
   (직전 round의 신선분)**다. narrator는 더 이상 advisor 호출에 inline되지 않는다 — main이 매 round
   직접 돌리고(결정 4) advisor는 파일만 읽으므로 tree가 depth 1에서 닫힌다. **directive는 두 Agent
   호출을 verbatim으로 작성해 넘기고 main은 relay만 한다** — LLM이 구성할 게 없어 가장 결정론적이다.
   정박 대상은 session 최초 prompt가 아닌 `/ploop:launch` handoff(`anchor.md`)다 — launch hook이
   인자를 verbatim capture하므로 원문과 정확히 일치한다.
8. **단일 model `opus[1m]`(main·advisor).** 추론 최대화와 compaction 빈도 감소가 같은 선택으로 수렴한다.
   narrator는 원본 slice를 해석해 서술하므로 `sonnet[1m]`/`medium`이다(`[1m]`은 대형 round slice 수용).
   narrator의 지시문은 main의 행동과 그 결과만 요구한다 — "생각"의 나열을 요구하면 `reasoning_extraction`
   safeguard가 첫 요청에서 거부하고, slice에는 추론 원문이 실리지 않아 얻는 것도 없다
   (`docs/research/narrator-wording-2026-12.md`). main은 session model이라 사용자가 `opus[1m]` 실행을 권장한다.
9. **advisor 호출은 round당 1회(PreToolUse token gating).** 소집 시점은 main의 판단이지만, 구문을
   벗어난 호출 — directive의 5-section verbatim 대신 main 자기 말이 가거나 한 round에 감사가 중복되는
   것 — 은 `advice.md` channel을 오염시킨다. 매 armed 정지가 1회용 token을 세우고 PreToolUse(matcher
   `Agent`)가 token이 있을 때만 통과시킨다(narrator는 read-only leaf라 gating 안 한다) — 소비 후 재호출은
   다음 정지가 재인가할 때까지 거부되므로, 보고에 대한 반응이 서사화된 뒤에야 재감사되는 순서가
   부수적으로 강제된다. stale token은 launch reset·`/ploop:on` 정규화가 지운다. **verdict의
   provenance도 이 token이 보증한다**(SubagentStop 관측이 제2 소스 — 상태 소유 절): provenance
   없는 round의 report 파일은 gate를 지난 advisor의 것이 아니므로 판정에서 제외된다 — main이
   token 문자열을 알아내 자기인증하는 우회로가 구조적으로 닫힌다. provenance 없는 정지의
   판정(working/bare)은 결정 14·24가 소유한다.
10. **advisor·narrator 호출은 background로 돌고, 순서는 gate가 잡는다.** 대화형 session에서 main이 띄운
    subagent는 background로 시작하고 Claude는 그 완료를 기다릴 수 없다(sub-agents 문서: fork mode — 기본
    on — 에서는 wait이 없고, 끄는 길은 session 전체의 fork를 없애는 env뿐이다). 그래서 directive는 기다림을
    지시하지 않는다: 두 호출 뒤의 정지를 background gate(결정 16)가 붙들고, 완료 알림이 main을 깨우며, 그
    사이의 재소집은 in-flight guard(결정 13)가 막는다 — advisor의 `advice.md`는 그 완료와 함께 놓이고 다음
    정지가 읽는다. narrator가 돌아온 뒤에 advisor를 부르라는 순서는 directive가 말한다: advisor는 그 서사를
    읽고, 그 파일은 arm 때 지워지므로 둘을 한꺼번에 띄운 감사는 직전 round의 서사 없이 돈다. 종전에는 두 호출에 `run_in_background=false`를 적어 동기 실행을 지시했다(2.1.233에는 그
    param이 있었다); fork mode가 기본이 된 뒤 이 session들의 Agent tool에는 그 param이 없고, 없는 param을 적은
    지시는 실패한 호출과 재시도만 남긴다. 빈 출력은 결정 14가 처리한다.
11. **logging: entry 3형 — `[[ Round N ]]` 서사·`[[ Audit K ]]` 보고·`[[ Stall ]]` 멈춤(결정 25).** round 서사는 그 round를
    narrator가 서술한 다음 정지에 append되고(한 정지 지연 — narration은 다음 round 초입에 생산된다),
    감사 보고는 읽힌 정지에 전문 그대로 append된다 — 종결 보고도 남는다: token 줄만 제거된 최종
    Audit entry가 종료 직전 기록되어 종결 사유(기한 종결의 미달 요약 포함)가 영속한다(기계 신호
    자체는 log에 안 남는다).
    보고가 소집 round의 서사보다 한 위치 앞서는 시간 skew는 buffering 없이 수용한다 — 보고는 자기
    내용으로 열리고 다음 서사가 반응을 설명하므로 독해가 무결하다. 번호는 각각 ledger의 `round`
    counter와 `advice_history` 길이다. advisor도 같은 log를 입력으로 받아 자기 직전 보고에 대한 main의
    반응·반박을 그대로 본다. 이 log가 turn의 유일한 완전 기록이라 launch가 anchor 원문(`[[ ANCHOR ]]`
    header)으로 새로 시작해 한 anchor가 log 하나를 소유한다.
12. **plugin 영역만, `settings.json` 불간섭.** 활성화는 `/ploop:launch` handoff이고 anchor 없이는 아무것도
    fire하지 않는다. 프로젝트 CLAUDE.md·rules는 main과 advisor가 상속하고 narrator는 받지 않는다(agent
    frontmatter `omitClaudeMd` — 2.1.271; 그 전에는 차단이 all-or-nothing이었다. 실측 2026-12, 2.1.335: plugin이
    실은 agent에서도 듣는다 — field 없는 agent는 project CLAUDE.md의 표식을 읽었고 field 있는 agent는 읽지 못했다). narrator는 받은 경로의 round를
    읽어 서술할 뿐이라 필요한 전부가 호출에 있고, advisor에게 그 repository의 규칙은 "끝났다"가 뜻하는 것의 일부다.
13. **advisor in-flight guard(cascade 차단).** advisor는 background에서 돌고(결정 10) main의 정지는 그
    사이에도 온다 — 그때 directive를 그대로 재주입하면 advisor가 매 정지 **증식**한다.
    PreToolUse가 `advisor_running`을 set하고 cycle 안에서는 SubagentStop만 이를 clear하며, Stop은 marker가
    있으면 in-flight로 보고 `exit 0` 대기한다. **수용한 trade-off**: SubagentStop 누락 시 marker leak로 stuck-active가 되나 `/ploop:on`이
    정리·정규화해 복구한다.
14. **이상 신호는 1회 교정 후 재발 시 정직한 사유로 종료(anomaly cap = 2) — 침묵 2회는 main의 비상
    종료권이다.** loop의 두 참여자(advisor·main)는 신뢰할 수 없는 LLM이라, 첫 이상엔 1회 교정 기회를
    주고 **연속 2회면**(종류 무관) 실제 사유로 종료한다. **단일 `anomalies` counter**가 어떤 이상이든
    증가시키고 **audit round와 working 정지에 0으로 reset**된다 — malfunction·bare가 교대해도 누적돼
    cap에 닿고, 며칠 간격의 무관한 ESC 2회는 절대 합산되지 않는다. (a) advisor가 돌고도 보고를 안
    쓰면(오작동) RETRY notice로 재소집을 지시한다 — round는 시간 구간이라 동결 없이 전진한다. 2회면
    오작동 종료. (b) directive가 bare 정지로 미응답이면(main의 침묵 또는 사용자가 끊은 turn) **권한
    분할**(완수 인증권=advisor·작업권=main)을 고지하며 재주입한다(DECLINE notice) — **이 notice가 침묵
    비상구("한 번 더 무응답이면 인증 없이 종료, `/ploop:on` 재개 가능")를 공개하는 유일한 지점이다**:
    평시 directive에 실으면 과신 main의 우회를 상시 광고하고, 영영 숨기면 두 번째 침묵이 informed
    choice인지 사고인지 구분 불능이 된다 — 결정의 순간에만 공개한다. 거부 근거는 slice→narrator로
    advisor에 닿아 타당한 거부는 advisor 완수 판정으로 관철되고(in-band 사용자 종결 지시도 이 경로),
    2회면 **완수 인증 없는 비상 종료**다 — 무한 루프 방지가 이 경로의 존재 이유이며, 완수로 위장하지
    않는다. 미소비 token은 ESC로 끊은 turn에서도 남으므로, main에 노출되는 문구는 주체를 특정하지
    않는 중의적 표현을 쓴다. 종료는 항상 실제 사유로 보고하고 `/ploop:on`으로 재개 가능하다.
    **수용한 한계**: bare 정지는 round를 전진시켜 `round.jsonl`을 침묵 slice로 덮어써 직전 round
    narration 1건이 유실될 수 있으나 audit-history(파일)는 무손실이다.
15. **종료·일시정지는 명시적 신호만 — prompt 경로에 command hook이 없다.** loop를 끝내는 신호는 advisor 종료
    token과 결정 14 failsafe뿐이고(자동 종료), 사용자는 이와 별개로 `/ploop:off`·`/ploop:on`으로
    pause/resume한다(상태 보존). UserPromptSubmit 경로는 task-notification·scheduled wakeup 같은 system
    prompt(`promptSource: system`)도 타고 launch가 background Agent 전개를 권장하므로, prompt를 개입으로
    취급하면 loop가 자기가 권장한 pattern에 죽는다 — 타이핑된 turn도 개입이 아니다(mid-turn 지시는 참여,
    in-band 종결은 결정 14 합의 경로로 advisor에 닿음). ESC 감지도 두지 않는다 — ESC는 turn만 끊고
    armed loop는 다음 정지에서 재개되며 공식 일시정지는 ESC 후 `/ploop:off`다. 2.1.335부터는 `Interrupt` hook
    event가 있다: 사람·다른 session·system 가운데 누가 끊었는지를 싣고, 끊긴 turn에는 Stop이 오지
    않는다(실측 2026-12 — 사람의 ESC가 `Interrupt:user`). 쓰지 않는다: 이 event가 표시하는 것은 끊긴 turn
    하나인데, 결정 14가 침묵으로 세는 것은 그 뒤 사람이 친 turn의 tool 없는 정지다 — 타이핑된 turn을 개입으로
    치지 않는다는 바로 위의 결정이 그 셈을 이미 정했고, event는 그 판정에 보탤 사실이 없다. 이 정책으로
    UserPromptSubmit hook이 통째로 사라졌다. turn이 돈다는 것은 gauge가 적지만 loop의 끝과 멈춤에는 닿지 않는다 —
    쉼을 선언한 loop의 물음이 도는 turn에 떨어지지 않게 할 뿐이다(결정 30).
16. **directive는 foreground·background가 모두 빈 정지에만 주입 — `background_tasks` gating.** round의
    판정과 다음 지침은 main이 위임 파도를 회수한 뒤라야 유효하다. foreground가 비었다는 것은 Stop이 fire한 것 그 자체이고, background는
    Stop 입력의 공식 배열 **`background_tasks`**(hooks reference의 Stop input — session cron은 따로
    `session_crons`)로 읽는다 — harness는 background가 남아 있어도 session을
    정지시키고 완료 event로 다시 깨우므로, gate가 삼킨 정지는 반드시 되돌아온다 — **단, gate된 background 중
    적어도 하나가 실제로 완료할 때만**(그 전제조건이 깨져도 잠은 heartbeat가 3h로 상한한다 — 결정 19). gate는
    **완료가 session을 깨운다고 명세가 보장하는 타입**에만 걸고, 모두 **조용히 대기**한다(exit 0):
    `subagent`·`workflow`(완료 알림), `MCP task`(server가 맡은 job과 2분을 넘겨 background로 옮겨진 MCP
    호출 — 결과가 task 알림으로 오고 idle한 Claude를 깨운다: mcp 문서; 실측 2026-12, 2.1.335 — 정지 입력에
    `type: "MCP task"`·`status: "running"`으로 실리고 완료가 session을 깨웠다), **running** `shell`(exit 시 재호출). heartbeat 이전에는 shell에만 집합당
    1회 "영원히 잠들 수 있다"는 교정 지시를 냈으나(`gated_shells` marker로 중복 방지), 잠이 3h로 상한된 뒤 그
    경고의 위협 주장은 거짓이 되고 교정 내용은 heartbeat audit이 실제 발생 시점에 나르므로 지시와 marker를
    철거했다(archive `2026-07-30-ploop-silent-shell-gate`) — stop 시점의 gate는 이제 할 말이 없다.
    `monitor`는 gate하지 않는다 — 감시의 끝(Claude가 띄운 것은 최대 30분, plugin의 것은 session의 끝)은 loop의 일이 끝났다는 뜻이
    아니다; `teammate`·`cloud session`은 돌아온다는 약속이 없다. 그 외 타입·미지
    타입·**running이 아닌 status의 shell**(list에 잔류한 terminal shell이 advisor를 영구 유예하는 구멍)·field
    부재(task registry 도달 불가 — 명세상 이때만 배열이 빠진다)는 gating하지 않는다: 실패 방향은 이른
    advisor이지 loop 정지가 아니다(status 부재만은 running으로 간주 — schema 표류 안전). 완료를 기다려야 하는
    background는 gating 유형으로 두고, server 같은 끝나지 않을 process는 session에서 떼어 띄운다 — task
    registry 밖이라 gate에 걸리지 않고 기한도 없다(`Monitor`의 감시는 2.1.271부터 30분 안에 끝나 그 차선이
    못 된다). 끝나지 않는 것이 shell 차선에 살아 있는 한 round 판정이 유예되는 문제는 heartbeat가 고치지
    못하며(잠만 상한한다), 그 예방선은 launch rule이다.
17. **docent 표면 — hook 0·쓰기 0, query-time 해석.** docent는 skill 본문(교리)과 read-only
    resolver(`docent` console script)가 전부다: hooks.json에 등록하지 않아 loop 기계와 접점이 없고,
    `disable-model-invocation: true`라 loop main이 스스로 교리를 주입해 orchestrator 정체성과
    충돌할 수 없다(launch·off·on과 같은 explicit-only class — define 둘만 model-invocable로 남는다).
    session 식별은 skill 인자가 아니라 resolver 해석이다 — 새 launch는 새 loop라 주입된 식별은 낡은
    subject를 가리키게 된다. data dir는 machine 전역이지만 목록은 resolver가 launch directory
    기준으로 강제한다: launch hook이 `{session}_project`에 기록한 launch directory(기록 없는
    active loop은 Stop hook이 backfill — 기록 도입 이전 fleet의 수렴 경로)가 호출 project dir
    (`--project-dir`, skill이 `"${CLAUDE_PROJECT_DIR}"`를 관통시킨다 — Bash env에는 CLAUDE_*
    주입이 없다, 실측 2026-07 — →env→cwd)와 일치하는 session만 나온다. 기록 없는 legacy는
    transcript 부모 이름의 관용 대응(오판은 과포함 방향)이 fallback이고, 둘 다 없으면 노출하지
    않는다 — 타 directory·판정 불가의 숨김은 내용 없는 개수 1행로만 고지된다(loop 기계는
    session_id 밖을 읽지 않으므로 stale loop의 유일한 교차 세션 표면이 이 열거였다). 판정을
    launch 기록에 두는 이유는 loop 수명이 transcript 보존기간(활동 기준 정리)을 넘기 때문이다 —
    장기 pause가 자기 directory에서 은닉되지 않고, 타 directory loop은 transcript 소멸 후에도
    재노출되지 않는다. `--exclude-converged`는 완료 anchor를 제외한다(기본 포함 — 끝난 loop
    회고는 1급 용례). docent의 subject는 그 목록의
    loop 하나다. data dir는 `--data-dir`(skill이 `"${CLAUDE_PLUGIN_DATA}"`를
    관통시킨다)→env→Claude directory의 `plugins/data/ploop-*` glob 순으로 해석한다 — placeholder의 skill 본문
    치환과 data dir layout(`plugins/data/{id}/`)은 공식 문서화되어 있다. transcript의 자리도
    문서화되어 있다(sessions·claude-directory: Claude directory — `CLAUDE_CONFIG_DIR`, 없으면 `~/.claude` —
    의 `projects/<project>/{session}.jsonl`과 `{session}/subagents/`); 거기 없으면 "not found"/"(absent)"로 답한다.
    resolver는 이 경로들을 출력해 worker 내부의 사후 판독을 연다 — advisor에 비가시인 worker 내부가
    docent에는 보이되, 산출의 판정은 여전히 gate가 소유한다(신뢰 model 불변).
18. **launch prerequisite assertion 레이어 — init provision + READ-only 검사.** ploop은 비자명한 Claude
    Code 설정에 mechanism이 걸려 있고 Claude Code 변경이 그 default를 뒤집어 환경을 silent하게 바꿀 수
    있다(nested subagent default 표류 5→1→3 — §왜 subagent인가). arm하는 두 문(`/ploop:launch`·`/ploop:on`)이 세 요구를
    검사해 미충족을 모아 block하고 각 fix를 한 알람으로 안내한다: ① nested subagent depth pin
    `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH >= 5`(orchestration 환경 계약 — loop 기계는 depth 1로 닫힌다),
    ② `autoCompactEnabled`, ③ permission mode `bypassPermissions`(무인 전제 —
    owner 결정 2026-09-28; 결정 25). bypass만이다 — auto는 classifier 연속 3·누적 20 차단 뒤 prompting으로
    돌아가 guard가 모든 행동을 deny하는 불능 session이 된다. mode는 hook 입력의 `permission_mode`(effective)로
    읽는다 — harness는 project·local settings의 `bypassPermissions`를 무시하므로 선언 read는 거짓 통과다.
    mode의 provision은 init이 아니라 운영자다(`claude --permission-mode bypassPermissions` 또는 user
    settings). (autoMemory·model은 강제 안 함 — owner 결정.) **idle compaction도 요구가 아니다**(0.61.0이
    `idleCompaction: false`를 요구했다가 owner 결정 2026-12-03으로 거뒀다): compaction 기계(결정 28)는 원인을
    가리지 않고 성립한다 — idle compaction에도 요약 지시와 재정박이 걸리고 기준 학습은 그것을 걸러낸다.
    잃는 것은 그 cycle의 사전 정비 하나이고, 끄면 대신 cache 만료 뒤 context 전체를 다시 읽는다 — 어느
    쪽이든 운영자의 설정이다. **thinking도 요구가 아니다**(2026-12까지 `alwaysThinkingEnabled: true`를
    요구했다): thinking은 기본이 on이라 `true`는 아무것도 바꾸지 않고, 항상 생각하는 model에서는 `false`도
    듣지 않는다(settings reference) — 아무것도 바꾸지 않는 key는 launch를 막기만 한다. init도 쓰지 않는다.
    **provision↔enforcement 분리**: settings
    쓰기는 `claude-automata init`의 본업(PREREQUISITES + env `"5"`)이라 거기서 심어 커밋된
    `.claude/settings.json`으로 기여 machine 전체에 전파하고, ploop은 **읽기만** 한다(결정 12 no-write 보존).
    **소스 = effective 우선**: nesting은 env라 `os.environ`(effective)으로 봐 settings.json만 고치고 재시작
    안 한 미반영 상태를 잡아 재시작을 강제한다 — declared read라면 "설정 있는데 안 먹는" silent 실패가
    재발한다; compaction은 runtime 신호가 없어 project settings.json의 선언을 읽는다(차선 — 그 선언은 user
    scope의 `false`를 이긴다).
    **auto-write 기각**: env는 startup 반영이라 재시작이 어차피 필요하므로 self-provision(=settings.json
    write=결정 12 위반)의 실익이 "한 줄 절약"뿐이다. 검사는 확장 가능한 tuple이라 향후 Claude Code 변경의 새
    요구를 한 줄로 더한다(모범 선례 템플릿).
19. **wake integrity — heartbeat: 침묵 3시간이 armed loop를 깨운다 (사람 감독 패턴의 기계화).** 결정 16의
    전제("exit이 깨운다")는 exit할 수 있는 background에만 성립한다. 종료 불가능한 background shell(실측
    2026-07: producer가 죽은 `until [ -s f ]; do sleep 60; done` — 32.8시간 손실)이 마지막으로 남으면 gate는
    wake 근거 0으로 exit 0을 반복하고, hook은 stop에만 돌므로 **정지 후에는 loop 자신의 어떤 코드도 구제할 수
    없다**. 사람 감독자가 이를 막는 방식은 단속이 아니라 관찰이다 — 몇 시간의 침묵을 보면 "뭐 하고 있나"를
    묻는다. heartbeat가 그 trigger를 그대로 재현한다: **armed loop의 모든 turn 끝 — stop(쉴 수 있는 정지는 빼고 — 결정 30), 그리고 API 오류로
    끝난 turn(StopFailure) — 이 `asyncRewake` hook으로 3h timer를 남기고**(fresh nonce가 이전 timer 전부를 대체; 3h 잠은 wrapper sh 자신(~1MB)이 1분씩 잔다 — `exec uv`는
    python으로 exec하지 않고 ~26MB로 상주하므로(실측 2026-07) python은 arm(nonce 기록·handoff 출력)과 fire 두
    순간만 돌며, fire의 exit code·stderr는 wrapper의 것으로 전파돼 harness가 관측한다), fire 시점에
    nonce가 여전히 최신이고 loop가 armed면 — 즉 **3h 동안 stop이 없었으면** — exit 2로 잠든 session을 깨워
    background audit을 지시한다(HEARTBEAT_NOTICE는 범주어를 쓰지 않는다 — `task`는 잔여 monitor·shell을
    audit 밖으로 밀어냈다(관측 2026-08)). 나중 stop이 있었거나 loop가 끝났으면 조용히 자멸한다:
    활발히 round를 도는 loop는 heartbeat를 듣지 않고, `/ploop:off`·수렴은 즉시 전 timer를 무장 해제한다.
    **왜 이 형태인가**: 잠드는 *이유*를 몰라도 된다 — 파일 대기·불투명 script·멈춘 subagent를 균일하게 3h로
    상한한다(0.50의 문자열 classifier는 결정 불가 판정·allowlist 쳇바퀴·양 소비처 공유 맹점으로 철회 —
    코드 단속은 agent 책임의 침범이었다. archive `2026-07-30-ploop-heartbeat` 참조). session cron(30일 만료로 — 2.1.330 —
    장기 mission에서 wake source가 소리 없이 소멸)·plugin monitor(experimental + Monitor 불가 host에서 무음
    skip)도 같은 이유로 기각. timer는 OS process라 compaction과 무관하고, payload는 fire마다 새로 생성된다.
    timeout 11100s는 2.1.220 번들 정적 분석(command hook timeout 무clamp)과 live canary(idle session이
    stderr payload로 깨어남 — `docs/research/asyncrewake-stop-hook-2026.md`)로 실측했다. **API 오류로 끝난
    turn도 arm한다**(2026-12): 그런 turn에는 Stop이 오지 않아(StopFailure), Stop에만 걸린 timer는 마지막 하나가
    울린 뒤 끊겼다 — 그 wake의 turn도 실패하면 아무것도 남지 않아, usage limit이나 장애 뒤의 loop는 사람이
    돌아올 때까지 잤다(reset이 24시간 넘게 남은 limit에는 harness의 자동 재개도 시작되지 않는다). 같은 timer를
    StopFailure에도 걸면 실패한 wake가 다음 timer를 남기고, API가 답하는 첫 wake에서 loop가 이어진다(주간 한도만 예외다 —
    수용한 한계) — 원인을
    가리지 않고 3h로 상한한다는 같은 원리다(실측 2026-12, 2.1.335: 닿지 않는 endpoint로 연 session에서
    StopFailure의 `asyncRewake` hook이 exit 2로 session을 깨웠고, 그 turn의 실패가 다시 hook을 불렀다 — 문서는
    이 event의 exit code를 버린다고 적지만 background wake는 그 밖이다). **대체된 timer는 1분 안에
    물러난다**(2026-12): 대체는 종전에 fire에서만 관측돼, 대체된 timer도 3h를 다 자고서야 자멸했다 — 살아 있는
    timer는 최근 3h의 turn 끝 수만큼이었다. background 완료가 session을 자주 깨우는 loop에서 그 수는 수십에서 백을
    넘었고(실측 33, 보고 113 — timer마다 sh와 `sleep` 두 process), 그 무리가 heartbeat notice가 audit하라는 바로
    그 background 목록을 채웠다. wrapper는 3h를 1분씩 자며 nonce 파일을 읽어, 다른 값이면 그 자리에서 무음 exit
    0 한다 — nonce는 arm마다 새 값이라 한 번 대체된 값은 다시 쓰이지 않으므로, fire 판정은 그대로이고 자멸만
    앞당겨진다. 읽지 못한 nonce는 증거가 아니다: 감시는 이어지고 fire가 판정하므로, wrapper가 짓는 경로가 state
    배치와 어긋나도 퇴행은 종전의 무리이지 잃은 wake가 아니다(같은 이유로 active marker는 보지 않는다 — off·수렴
    뒤의 timer는 loop마다 많아야 하나다). 출력 없이 exit 0으로 끝난 async hook은 harness가 아무것도 배달하지
    않고 wake 상한은 exit 2만 센다(2.1.337 번들) — 조기 자멸은 대화에도 상한에도 닿지 않는다. 기각: 새 arm이
    이전 timer를 PID로 kill(끝난 timer의 PID를 이어받은 무관한 process가 죽는다), python의 매분 판정(분마다
    interpreter 기동), session당 하나의 연장 timer(harness가 hook을 제 timeout에 죽여 결국 같은 교대가 필요하다).
    wake가 어느 날 조용히 죽으면 pre-heartbeat 현상 유지로 퇴행할 뿐 새 피해는 없고, 하위 harness 우려는 root canon의
    auto-update 전제가 배제한다. advisor는 결코 arm하지 않아 결정 16의 소집 계약은 불변이다 — 유예의 길이
    자체는 결함이 아니며, heartbeat wake가 잦아지는 것이 아니라 잠이 유한해지는 것이다.
20. **deadline — 시계는 정보(양 참여자 배달), 집행은 advisor.** anchor 최상단 frontmatter
    `deadline:`(ISO 8601, timezone 필수)을 Stop hook이 directive 조립 시점에 한 번 읽어 status 한 줄
    (`deadline: 2h 13m remaining`·`expired 23m ago`·parse 불가 시 unreadable로 원문 표면화 — 조용한
    무장 해제는 거짓 안심이다)을 **두 위치에** 싣는다: directive header(소집 시점을 정하는 main의 결정
    변수)와 advisor prompt(관측 공백 보전 — advisor는 Bash가 없어 시계를 못 읽는다). 미선언 anchor는
    비용 0. 제 끝을 선언한 anchor(결정 26)에서는 hold의 header 한 줄이 전부다 — 집행할 advisor가 없어
    만료에 닫히는 분기도 없다. **expired는 directive의 "계속 작업" 분기를 닫고 소집 자체를 지시로 만든다** — 마감 판단
    (잔여 내 wrap-up 조율, 경과 시 종료 — instruction 판단 절이 명시)은 여전히 advisor의 mandate다.
    기한 종결은 전용 token(`DEADLINE_EXPIRED_…`)으로 닫혀 완수 인증과 사유가 분리된다 — 종료를
    위장하지 않는다는 결정 14의 원칙이 hook의 cause 문자열까지 관통한다.
    threshold 자동 off는 기각했다: off는 무통보 인간 전용 pause라 마지막 시간(정확히 wrap-up 창)을 절단하고,
    인간 pause와 기계 만료를 같은 상태로 접어 구별 불능을 만들며, 결정 19가 폐기한 코드 단속을 재도입해
    종결 권위를 이원화한다. 마감을 넘긴 기절은 heartbeat(결정 19)가 깨워 다음 stop에서 advisor가 경과를
    본다 — 잠은 heartbeat가, mission은 deadline이 상한하고, 집행은 둘 다 advisor다.
21. **queue 주소는 기계가 배달한다 — 지시와 같은 turn에.** launch skill 본문은 candidates 축적을
    지시하므로, launch hook이 arm 성공 경로에서 `UserPromptExpansion`의 `additionalContext`(공식
    hook 계약 — 확장된 prompt와 나란히 실린다)로 경로를 함께 배달한다. 차단 3종과는 배타다. 주소가
    첫 Stop에야 도착하면 round 0의 지시는 지시대상 없는 dangling reference가 되고, main은 그것을
    자기 경로로 해소한다 — 그러면 경로를 소유한 기계 전부(advisor 입력의 조건부 라인, 종료 notice의
    drain)가 빈 파일을 읽는 채로 정상처럼 보인다. 관측 신호가 없는 divergence라
    "첫 directive에서의 self-healing"(main의 자발적 이주에 의존)으로는 bound되지 않는다. directive의 상시
    라인은 유지 — launch는 최초 공급, compaction 재정박(mechanism 2)이 재공급, directive(제 끝을 선언한
    anchor의 loop에선 hold)는 매 정지의 재안내로 역할이 갈린다. loop의 종류도 launch가 같은 turn에 말해야 할
    기계의 사실이라 같은 배달이 주소 앞에 싣고, 재정박이 anchor 앞에 되싣는다(결정 26).
    `/ploop:on`·`/ploop:off`는 배제한다: 두 skill 본문은 candidates를 지시하지 않아 해소할 참조가
    없고, 배달 없는 배달은 text의 단조 증가다. memory의 주소도 같은 배달에 실린다 — 같은 turn, 한
    문구, queue 앞(결정 27).
22. **advisor는 완수 gate다 — per-round 소집 폐지 (2026-08 재설계).** 종전 advisor는 매 round "미고려
    영역"을 도출하는 ideation engine이었다 — 완료 조건 없는 purpose anchor에 맞는 형태인데 실사용
    100%가 mission이라, 주 산출물이 "지난 round 작업의 결함 찾기"가 되는 복잡도 재귀와, 며칠짜리
    mission에서 과거 판단 재고의 실효성 소멸을 실측했다. 재정의: advisor는 anchor 좌표를 인용한
    판정만 하는 verifier이고(root 검증자 계약의 시행 — 좌표 없는 지적 금지·상태가 서사를 이김·독립
    gate 통과 증거는 재검증 대상이 아님), 소집은 main의 판단이며(완수 주장 또는 자발 감사 — 같은
    instruction이 두 용례를 덮는다: 미완이면 미달 목록, 완수면 token), main은 보고를 지시가 아닌
    관찰로 소비한다(채택·반박은 main의 판단, 반박은 narration을 타고 다음 감사에 닿는다). **침묵 종료
    (B안 — main 자기인증)는 기각했다**: 감사 여부를 main의 확신이 정하면 과신 표본일수록 gate를
    우회하는 역선택이고, C(advisor 서명)와의 비용 차이는 mission당 호출 1회다. 침묵 2회는 비상
    종료권으로 보존된다(결정 14). purpose anchor는 이 instruction 밖이다 — 그 cadence는 결정 26이다
    (define-purpose가 `end: own`을 쓴다; key 없이 쓰인 purpose anchor는 advisor loop로 돌고 instruction이
    종결 token을 막는다).
    **harness가 주는 판정자로 바꾸지 않는다** (2026-12 문서, 2.1.358까지). `/goal`은 같은 자리에서 정지를 되돌리지만
    그 evaluator는 대화만 읽고 tool을 부르지 않아 상태를 실측하지 못하고, 완수 없는 anchor는 "impossible" 판정이
    풀어 버린다 — 대화가 스스로 증명하는 짧은 목표에는 `/goal`이 더 싸고, loop는 그 자리를 다투지 않는다. Stop의
    agent hook(`type: "agent"`)은 tool을 쥔 판정자라 소집의 간접(결정 2)을 없앨 자리지만, experimental이고 매 정지마다
    판정한다 — 여기서 폐지한 per-round 구독이다. 소집 시점을 main이 정할 수 있게 되면 다시 본다.
23. **narration은 per-stop, narrator는 main이 직접 호출한다.** 감사가 드물어지면 "마지막 감사 이후
    전체"가 한 slice가 되어 narrator context를 넘을 수 있다 — per-stop cadence는 slice를 구조적으로
    한 round로 bound하고, loop.log를 실시간 flight recorder로 유지하며(docent·recap·감사 입력의 단일
    소스), 합의 지연(steering·반박 1-stop)을 보존한다(결정 4). narrator가 advisor 호출에서 빠지면서
    advisor는 아무도 spawn하지 않는다 — loop 기계의 nesting 의존이 소멸하고(§왜 subagent인가) advisor
    toolset에서 `Agent`를 disallow해 봉인한다. 비용은 stop당 sonnet 1회 — 폐지된 stop당 opus-max
    구독보다 한 자릿수 작다.
24. **bare 정지는 tool batch의 부재로 판정한다.** failsafe의 과녁은 침묵(tool 활동 없는 무응답 정지)이지
    소규모 작업이 아니다. directive의 첫 줄이 tool 호출(narrator relay)이므로 tool을 한 번도 부르지 않은
    round는 directive가 답해지지 않은 round다 — harness가 stop-block cap에 쓰는 것과 같은 선이다("resets
    each time Claude calls a tool", 공식 hooks 문서). PostToolBatch hook이 main의 tool batch마다 marker를
    찍고, 정지가 그 mtime을 audit token(arm마다 다시 쓰이고, 소집이 없던 정지에는 남아 있다)의 mtime과
    견준다: marker가 token보다 이르면 bare다. marker가 아예 없으면 — hook이 이 loop에서 한 번도 fire하지
    않았다 — 판정하지 않는다: 건강한 loop의 오판 종료가 정체 zombie의 지연 검출보다 큰 해악이고, hook이
    죽은 harness에서 모든 round가 bare로 읽히면 loop는 두 round 만에 끝난다. 같은 mtime도 working으로
    읽는다(file timestamp는 coarse clock이다). **종전 판정은 죽었다**: transcript의 line 증가(T=15)는
    2.1.300부터 request 기록 row가 섞이면서 두 대역을 가르지 못한다 — bare turn이 5–73 line(p50 10), tool
    turn이 7 line부터다(실측 2026-12, 2.1.334: `docs/research/bare-stop-signal-2026.md`). 작은 working
    round가 bare로 읽혀 두 번이면 loop가 잘못 끝났다. **수용**: narrator relay만 하고 멈추는 정지는 tool
    batch가 있으므로 working으로 읽힌다 — 종전과 같다.
25. **무인 guard — 사람을 기다리는 dialog는 없다.** loop를 launch한 session은 그 뒤 끝까지 무인이다 —
    `anchor.md` 존재가 그 사실이다(launch만 쓰고 아무도 지우지 않는다; 두 번째 marker는 같은 사실의 중복).
    armed 구간이 아니라 session인 이유: `/ploop:off` 뒤의 turn도 사람 없이 돈다(운영 도구가 off 뒤 정리
    turn을 시킨다) — 사람의 작업은 새 session의 몫이다. 무인 session에서 `guard` 하나가 네 event를 답한다:
    PermissionRequest는 tool별 사유로 deny(질문 → 스스로 결정·가정 명시·계속, 그 밖 → 같은 형태 재시도
    금지·승인이 필요 없게 고치거나 미완으로 두고 계속, 삭제는 정확한 절대 경로), `EnterPlanMode`는 진입 전
    deny, Elicitation은 decline, 답하지 못한 대기(Notification 5종 — 권한 prompt·elicitation의 6초 대기,
    usage-limit 자동 재개의 절전 대기·포기)는 loop.log `[[ Stall ]]`. **allow는 없다** — guard는 기다림을
    없앨 뿐 승인을 대신하지 않는다. 실측(`docs/research/unattended-dialogs-2026.md`, 2.1.283):
    critical-path 삭제·`AskUserQuestion`·`ExitPlanMode`가 모두 PermissionRequest로 오고 deny는 dialog 없이
    즉시 적용되며, subagent·workflow agent의 요청도 main의 `session_id`를 싣는다. plan mode만 사전 deny인
    이유: 진입은 hook 결정 없이 통과하고 이탈만 승인을 요구해("plan approval never auto-resolves on
    idle"), 이탈을 deny하면 session이 plan mode에 갇힌다. **기각**: tool별 PreToolUse guard(그물이 이미
    받는다), harness의 critical-path 판정을 shell로 재구현한 사전 guard(형태 열거는 harness 진화마다 자라는
    부채 — harness가 판정해 그물로 보낸다), dialog 기한 settings의 provision(user scope라 plugin이 줄 수
    없고 결정 12 — 기본값 `autoContinueAtUsageLimit` true·`dialogExpiry` 5m이 무인에 맞다), 그리고 같은
    까닭으로 `permissions.denyInsteadOfPrompting`(2.1.319 — prompt를 기다릴 tool call을 deny하고 질문·plan
    mode를 빼며 elicitation을 취소한다: guard가 하는 일이지만 user·managed·`--settings`에서만 듣고 hook이
    켜짐을 볼 수 없다 — 운영자가 더하는 겹일 수는 있어도 guard를 대신하지 못한다). **usage limit의 자동
    재개에는 상한이 있다**(interactive-mode 문서): 사람의 prompt 없이 세 번까지이고, reset이 24시간 넘게
    남은 limit(주간 한도)에는 대기 자체가 시작되지 않는다 — 그 뒤의 깨움은 heartbeat의 몫이나(결정 19), 주간 한도의
    메뉴는 그것도 막는다(수용한 한계). 비무인 session에서 guard는 marker 부재로 즉시 무음이라 사람의 dialog는 평소대로다.
26. **anchor가 제 끝을 선언한다 — `end: own`의 loop는 붙들되 감사하지 않는다.** frontmatter `end: own`은
    `deadline:`처럼 anchor의 사실이다: 끝은 anchor 자신의 것이고(run의 끝은 운영 도구의 완료 command, purpose의
    끝은 `/ploop:off`뿐) 어떤 loop agent도 인증하지 않는다 — 인증할 것이 없으니 advisor가 없고, advisor가 없으니
    그 독자를 위한 narrator도 없다. 정지는 background gate(결정 16)까지 advisor loop와 같고, 그 뒤 **hold**로
    `exit 2`한다: directive에서 narrator·advisor에 속한 것을 걷어낸 나머지 — 자기감사 두 줄(directive step 2와
    한 상수), `Nothing remains -> do what your anchor says comes next.`, memory와 candidates 주소(결정 21의 매 정지
    재안내), deadline이 있으면 그 status header(정보일 뿐 — 결정 20). 셋째 줄이 끝을 말하지 않는 이유: 이
    loop에서 어떤 정지도 끝이 아니므로, "end"라는 낱말은 hold의 교착을 부르고 purpose의 agent를 멈춤으로
    민다. hold 밖의 것은 없다 — slice·ledger·token·삭제가 없어 정지는 armed marker·`background_tasks`·anchor
    frontmatter의 순수 함수이고, `loop.json`·`round.jsonl`·`advisor_token`이 정지로 생기지 않는다(`/ploop:on`의
    정규화는 ledger를 쓰지만 정지가 읽지 않는다). bare 정지 규칙(결정 14·24)도 없다: 그 규칙은 main이 부르지
    않을 권위로 교착을 끝내는데 여기엔 그 권위가 없고, 그 종료는 session이 막힌 바로 그때 heartbeat를 무장
    해제한다 — 침묵하는 main의 상한은 harness의 연속 continuation cap이고(기술 risk 1), 그 뒤의 잠은 heartbeat가
    깨운다(결정 19). loop는 `/ploop:off`나 session의 끝으로만 끝난다. PreToolUse(`Agent`)는 이 loop에서
    narrator·advisor 호출을 모두 `exit 2`로 거부한다 — agent listing이 모든 session에서 advisor를 종결 권위로
    소개하므로, "loop agent 없음"은 hold의 문구가 아니라 gate의 사실이어야 한다. `end:`의 다른 값은 빈
    anchor처럼 launch를 차단한다 — 읽지 못하는 선언이 다른 종류를 며칠 arm해서는 안 된다. 종류는 쓰일 때마다
    `anchor.md`에서 읽는다: launch가 쓰고 개정(결정 29)도 종류는 바꾸지 못하므로 marker가 필요 없다. 선언이
    command가 아니라 key인 이유: key를 모르는 구버전 plugin은 그 anchor로 오늘의 advisor loop를 돌 뿐이지만,
    모르는 command는 launch를 실패시킨다. **loop notice는 skill 본문을 떠났다**: 정적 본문은 anchor에 따라
    갈릴 수 없고 그 첫 문장(loop는 advisor의 판정으로만 끝난다)은 이 종류에서 거짓이며, 조건부 문구는 모든
    mission에게 자기 것이 아닌 출구를 알린다 — 그래서 launch hook이 종류의 notice를 queue 주소 앞에 실어
    보내고(결정 21) 재정박이 anchor 앞에 되싣는다 — harness는 10,000자를 넘는 hook context를 첫 2,000자
    미리보기로 넣으므로(공식 hooks 문서), notice와 주소는 어떤 anchor 길이에서도 그 안에 있어야 한다(종전에
    notice를 compaction 너머로 나르던 것은 skill 본문 re-attach였다). **결정 22와의 관계**: 자기인증(B안)의
    기각 근거는 main의 확신이 감사 여부를 정하는 역선택인데, 여기서 정하는 자는 anchor의 작성자이고 launch에
    한 번이며, loop의 어떤 기계도 — 개정(결정 29)도 — 그 선언을 바꾸지 못한다. 이 종류가 아끼는
    것은 advisor 호출 1회가 아니라 loop 전부다 — 완료 command 앞에서 멈춘 운영 도구의 worker session에서 첫
    directive의 narrator는 launch 이후 전부를 읽어, 짧은 run의 loop 하나에 $10–18·6–10분, 긴 run에서 narrator
    482 요청이 들었다(worker session 실측 2026-11). purpose anchor는 이 key로 22가 남긴 cadence 과제를 닫는다 —
    define-purpose가 key를 쓰고 anchor가 제 끝을 스스로 말하게 한다. define-mission은 쓰지 않는다: mission은
    자신을 인증할 advisor를 지킨다.
27. **memory — loop가 compaction 너머로 들고 가는 것의 자리.** 몇 주짜리 loop에서 main의 context는 거듭
    요약으로 줄어든다. 그 너머로 가야 하는 것 — 진행 상태, 전략, 발견, mission 수행용 코드, 큰 조사 문서와
    참고 자료 — 은 승격 대기열(candidates)의 형태에 들어가지 않고, agent가 제각각 만든 자리는 기계가
    모르는 자리라 compaction 뒤 주소가 유실된다(owner 관측 2026-12). 그래서 launch가 session마다 directory
    하나(`{session}_memory/`)를 만들고 주소를 queue와 같은 경로로 배달한다 — launch turn, compaction 재정박,
    매 정지(결정 21). 주소의 문구는 "loop memory"다 — auto memory가 켜진 session의 system prompt에는 같은
    이름의 다른 directory가 있어 맨 "memory"는 둘을 겹친다(live 실측 2026-12-02, 2.1.334). **형태는 main이 정한다**: 문서·코드·자료·query할 수 있는 저장소. schema·색인·검색
    도구를 싣지 않는다 — 구조는 mission마다 다르고, plugin이 결정론으로 줄 수 있는 것은 자리와 주소뿐이다.
    **자리는 data dir다**(plugin update를 넘어 남고, ploop을 마지막 scope에서 uninstall하면
    `--keep-data` 없이는 지워진다 — plugins reference): system temp는 재부팅·temp 청소에 사라져 loop보다 수명이 짧고(candidates가
    그랬다), repo 안의 gitignored 경로는 `git clean`에 지워지고 worktree마다 갈리며 tx close의 잔여 판정에
    걸린다. data dir는 보호된 `~/.claude` 아래지만 loop는 bypass 전용이라(결정 18) main과 worker의 쓰기가
    묻지 않고 통과한다 — 실측 2026-12-02, 2.1.334: bypass session에서 data dir 아래 Write·Edit·Bash 쓰기와
    subagent의 Write가 PermissionRequest 0회로 성공했고, 공식 permission-modes 문서의 protected-path 표도
    bypassPermissions를 Allowed로 적는다. candidates는 memory 안의 파일이 되어 같은 내구성을 얻는다 — 대기열
    계약(주소 배달·advisor 조건부 라인·drain)은 그대로다. **기계는 memory를 고치지도 지우지도
    않는다**: relaunch도 그렇다 — 삭제는 비가역이고, 같은 session의 relaunch는 같은 context 계보라 이전 기억이 여전히 그 main의
    것이다. queue도 같다(종전에는 launch가 비웠다: anchor를 고쳐 다시 launch하는 운영자가 승격 전의 사실을 소리 없이 잃었다). 읽는
    것은 둘뿐이다 — queue의 비어있음, 그리고 anchor가 이름 지은 file의 본문. **자리는 anchor가 정할 수 있다** (`memory:`, 0.79.0):
    끝이 없는 loop는 session을 갈아탄다. session에 묶인 directory는 새 session에 닿지 않아, 그런 loop의 anchor는 제 기억이 다른 곳에
    있다고 산문으로 말해야 했고 기계는 매 정지와 compaction마다 제 주소를 되말했다 — 두 주소의 화해는 main의 몫이었다. 이제 한 주소다:
    이름 지은 곳(launch directory에서의 상대 경로, 절대 경로, `~`)이 모든 배달에서 main의 memory다. **file이면 본문도 놓는다** —
    launch와 compaction 뒤, 곧 main의 context에 그것이 없는 두 자리에서. 주소만으로는 읽을지가 main의 판단에 달리는데, 무엇을
    잊었는지는 잊은 쪽이 모른다(anchor를 pointer로 두지 않는 것과 같은 까닭). directory는 어느 것이 그 본문인지 말하지 않으므로 주소만
    간다. 본문은 재정박과 다른 hook(`remember`)이 나른다: harness는 hook 출력의 한도(10,000자)를 hook마다 따로 세므로 anchor와
    기억이 서로의 자리를 먹지 않는다. 넘치는 본문은 잘라 싣고 잘렸다고 말한다 — 온전해 보이는 반쪽은 다시 읽히지 않는다. **이름 지은 곳은
    main만의 것이다**: subagent의 정비 지시와 요약 지시는 ploop의 directory를 가리킨다. 한 agent 앞에 놓이는 글을 여럿이 고치지
    않는다. queue는 어느 경우에나 ploop의 directory에 있다 — 기계가 읽는 file은 기계가 아는 자리에 둔다. 개정(결정 29)은 `memory:`를
    바꿀 수 있다: 자리이지 loop의 종류가 아니다. 기각: 이름 짓지 않은 loop의 memory에서도 본문을 놓기 — 무엇이 그 본문인지 정해진 이름이
    없고, 청하지 않은 loop의 context가 바뀐다. advisor
    입력에도 싣지 않는다 — memory는 main의 서사이고 판정은 상태가 한다(결정 22). 장기기억이 아니다: gate를
    지나지 않았고 loop와 함께 죽으며, 남길 가치는 candidates를 거쳐 repo로 간다(root MEMORY.md). memory
    이전에 launch된 loop는 정지에서 수렴한다 — directory가 생기고, 매 정지가 temp의 옛 queue를 memory의 queue로
    쓸어 넣는다(gate가 붙든 정지는 새 주소를 알리지 못하므로 한 번의 이동으로는 닫히지 않는다).
28. **compaction 정비 — 막지 않고, 앞에서 알린다.** memory(결정 27)는 낡으면 해롭고, compaction은 그것을
    바로잡을 원본 context를 가져간다. 그래서 context를 잃기 직전의 agent에게 정비 지시를 보낸다 —
    `First clear the work environment of what your work left there and no longer needs. Then bring the loop
    memory up to date with what you now know …` — 사람이 `/compact` 앞에 부르는 `/ploop:prepare-compact`와 자동 compaction 앞의
    hook이 한 문구를 쓴다. **정비는 context보다 오래 사는 둘을 차례로 맞춘다 — 작업 환경, 그다음 memory.**
    작업이 환경에 남긴 것(agent·process·임시 파일·worktree·branch …) 가운데 무엇이 아직 쓰이는지도 이
    context만 안다: compaction 뒤에는 까닭 모를 흔적을 지울 근거가 없어 남기게 되고, 그래서 흔적은
    compaction마다 쌓이기만 한다. 환경이 먼저인 이유는 memory가 남은 것만 적게 하려는 것이다. 문구는
    도달할 상태만 말한다 — 치울 것의 종류도 방법도 적지 않는다, 환경을 아는 agent의 재량이다. 까닭도
    따로 적지 않는다: 첫 줄의 사실(여기에만 사는 것은 사라진다)이 두 일 모두의 까닭이다.
    치울 범위는 받는 agent 자신의 작업이 남긴 것이다 — 그 context가 판정할 수 있는 전부이고, 지시를 받는
    subagent 곁에는 남의 작업이 있다. 지시가 compaction마다 한 번 나가므로 긴 mission은 이 정리를
    cycle마다 거친다. **자동 compaction은 붙들지 않는다.** PreCompact hook은 compaction을 막을 수 있고 막힌 시도는 매 request마다 되돌아오지만, local
    session에서는 request가 compaction 없이 나갈 수 없게 된 시도에서도 차단이 존중되어 그 request가
    실패한다 — 그리고 hook은 그 경우를 알아볼 수 없다(실측·번들 분석 2026-12, 2.1.334:
    `docs/research/compaction-gate-2026.md`). threshold와 window 사이는 약 33K token뿐이라, window를 model
    한계에 맞춘 session에서는 붙든 동안의 Read 하나가 벽을 넘긴다. 정비를 얻자고 session을 걸지 않는다 —
    runner도 두 compaction entry의 exit를 0으로 고정한다(`uv`의 자체 실패가 exit 2, 곧 차단이다).
    **지점은 harness에게 묻고, 답이 없으면 관측으로 안다.** 설정을 해석하지는 않는다: window는 환경변수·
    설정(한 파일 안에서 model별 값이 전역 값을 대체한다)·계정·experiment·model 기본값 순으로 harness가
    정하는데, 계정과 experiment는 server의 것이라 hook이 볼 수 없고 기본값은 release가 옮긴다(2.1.334:
    1M model의 `auto`가 400K). **gauge**(`hooks/gauge.ts` — harness 안에서 도는 hooks module)는 harness
    자신의 수치를 읽는다: armed loop의 agent가 request를 마칠 때마다 그 응답의 `usage`를
    `$.session.usage()`의 `autoCompactThreshold`에 대고, 6만 token 안이면 그 agent의 표시를 남긴다. 엔진은
    마지막 `usage`에 그 뒤 더해진 것의 추정을 얹은 크기가 이 값에 닿을 때 compact하고, main과 같은 model의
    subagent도 같은 지점에서 compact된다(실측 2026-12-03, 2.1.334·2.1.335 —
    `docs/research/compaction-gate-2026.md`). 그래서 session의 첫 cycle부터 맞고 transcript의 지연도 없다.
    **gauge는 얹힌 것이지 받치는 것이 아니다**: 그 interface는 early access다 — 타입 정의가 release 사이의
    무예고 변경을 적고, Anthropic이 원격으로 끌 수 있고, `disableAllHooks`·`allowManagedModsOnly`가 막는다.
    그래서 이 정비에서 gauge는 hook이 읽는 표시를 남길 뿐이고, 표시가 없는 자리에서는 아래의 관측이 그대로
    일한다 — module이 load되지 않아도, 그 hook이 throw해도(엔진은 그 hook만 건너뛰고 request의 결과를
    둔다) command hook은 전부 돈다(실측). session의 수치는 main의 model 것이라, 다른 model의 subagent에는
    gauge가 말하지 않는다. gauge는 agent의 종류도 올 compaction의 종류도 모른 채 표시를 남기므로, 표시를
    확정하는 것은 PreCompact다 — loop agent의 것까지 세우거나 거둔다(지시와 요약 지시는 여전히 그들의 것이
    아니다). 관측은 compaction이 끝난 자리에서 읽는다: PreCompact는 window가 일으킨 compaction(자동이고 transcript가 방금
    쓰였다 — idle compaction은 마지막 request 54분 뒤에 온다)에 표시를 남기고, 그 뒤의
    SessionStart(`compact`)가 표시를 보고 transcript의 마지막 답을 그 model의 기준으로 적는다. PreCompact의
    시점은 기준이 못 된다: harness가 요약을 배경에서 미리 계산하면 PreCompact는 그 계산이 시작될 때 한
    번 오고, 그 지점은 compaction의 수만 token 앞부터 compaction 그 자리까지 움직인다. **지시는 기준의
    6만 token 앞에서 한 번 나간다**: PostToolBatch가 매 tool batch 뒤 그 agent의 reading을 기준에 댄다.
    폭은 owner의 운영 수치다 — 1M window에서 compaction까지 6%가 남았을 때. 표시가 서 있으면 기준 없이도
    보낸다 — gauge가 남긴 것이든 PreCompact가 남긴 것이든. gauge가 말하지 않는 자리에서는 PreCompact의
    표시가 그 model의 첫 compaction이 주는 유일한 예고다. reading은 그 agent transcript의
    마지막 assistant row의 `usage`다 — hook이 message row를 읽는 유일한 자리이고(결정 4의 금지선 밖:
    slice는 여전히 line cut이다), compaction boundary를 먼저 만나면 reading은 없다(그 앞의 답은 사라진
    context의 것이다). 읽히지 않으면 아무것도 보내지 않는다. subagent도 같다 — event는 `agent_id`를 싣고
    transcript는 session의 `subagents/` 아래에 있다. worker가 지휘받은 일의 실제 맥락을 쥐고 있으므로
    (결정 1) 정비가 가장 필요한 자리다. 지시의 marker는 그 agent의 compaction과 launch만 지운다 —
    SubagentStop은 turn의 끝이고, 재개된 subagent는 context를 그대로 쥔다. advisor와 narrator는 뺀다:
    지킬 memory가 없다. **지시가 닿지 못한 cycle은 요약이 받는다**: PreCompact의 stdout은 harness가 요약
    지시로 쓰므로, 매 compaction의 요약에게 memory의 경로와 memory가 아직 담지 못한 것을 적으라고
    말한다 — subagent에게는 그 요약이 memory의 주소를 되찾는 유일한 길이다. **skill 본문은 지시를 싣지
    않는다**: 호출된 skill 본문은 compaction마다 다시 붙으므로, 지시는 hook의 context로 가서 compaction과
    함께 요약된다. **재정박은 main의 것만**: subagent가 compact될 때도 SessionStart(`compact`)가 그
    `agent_id`로 fire한다(2.1.323) — anchor를 받은 worker는 자신을 loop의 main으로 읽는다. 기각: gauge로
    관측을 대체하는 것 — interface가 바뀐 release에서 모든 cycle이 PreCompact의 예고(여유 0–5만 token)로
    내려앉는다; 관측을 남기면 그 release의 동작은 gauge 이전과 같다. interface가 안정을 약속하면 관측
    (transcript reading·기준 학습)을 지운다. gauge가 지시까지 전달하는 것 — 문구와 상태의 home이 둘이 된다.
29. **rebalance — 사람이 부르는 중간 점검, anchor 개정의 유일한 문.** 몇 주짜리 loop는 두 가지를 겪는다:
    지나온 길과 전략을 따져 볼 때가 오고, anchor가 낡는다 — 시도를 거듭하며 anchor가 가리키던 것보다 나은
    방향을 알게 되기 때문이다. 종전에는 owner가 점검 요청을 손으로 쓰고 `anchor.md`를 직접 고쳤다.
    `/ploop:rebalance [focus]`가 둘을 한 번에 연다: main은 지나온 길·나아갈 길·현재 전략·anchor의 방향을
    기록(loop log·audit-history·memory)에서 검토하고 — 초기 round에 대한 main의 기억은 이미 요약이다 —
    전략은 memory에, 방향은 anchor에 반영한 뒤 사용자에게 보고한다. **brief는 방법이 아니라 자리와 물음을
    준다**: 자리는 진행 중인 round와 전략의 바깥 — launch가 당연시한 것, 실제로 걸은 길과 그 길이 지나친
    것, 지금 선 곳, launch 이후 달라진 것을 한눈에 두는 곳이다. 물음은 하나다: 지금 아는 것을 다 아는
    사용자가 이 loop를 오늘 launch한다면 무엇을 청하고 main은 어떻게 좇겠는가. 경로를 고른 agent의 자기
    검토는 그 경로의 확인으로 기울므로 brief는 더 나은 경로를 찾으라고 말하고, 개정의 기준도 그 물음에서
    나온다 — 그 사용자가 다르게 청했을 자리만, loop가 해낸 것 쪽이 아니라 사용자가 좇는 것 쪽으로. 기록의
    경로와 개정의 파급은 사실로 적는다: 개정은 옛 text 위에 섰던 전부를 다시 판정하고, 새 text는 옛
    text를 통째로 대체한다(빠진 것은 더는 요구가 아니다). 그 전부가 무엇인지는 열거하지 않는다 — brief가
    청하는 것이 바로 그 추적이고(개정 전에 따지고 개정 뒤에 관철한다), 목록은 목록 밖을 가린다.
    **anchor는 사용자의 의도다 — loop는 제 목표를 스스로 고쳐 쓰지 않는다.**
    그래서 개정은 사람의 행위를 요구하고, 타이핑된 slash command가 그 행위다: UserPromptExpansion은 사람의
    command에만 fire하고 skill은 model이 부를 수 없으며, hook이 그때 남긴 token이 있어야 개정
    entry(`amend-anchor` — main이 Bash로 부르는 runner entry)가 듣는다. 권한은 그 turn의 것이다: 개정 한
    번에 쓰이고, 쓰이지 않으면 turn을 끝내는 정지가 거둔다. background를 기다릴 뿐인 정지는 거두지
    않는다 — 검토를 위임한 rebalance가 살아 있어야 한다. 시간 만료는 두지 않았다: turn의 끝이 권한의
    끝이다. **개정이 못 바꾸는 것은 loop의 종류다**: `end:`나 `rest:`가 달라지면 다른 loop이고(결정 26·30) 그것은
    launch의 일이다. deadline을 포함해 그 밖의 전부는 개정의 것이고, 개정의 옳음은 기계가 판정하지 않는다 —
    보고가 사람에게 가고, loop log의 `[[ Anchor amended ]]`가 전문과 출처를 남겨 advisor가
    action-history에서 본다(advisor는 감사마다 anchor file을 읽으므로 개정본이 곧 판정 기준이다). **옛
    원문은 계속 돌아온다**: launch skill 본문의 `<ANCHOR>`는 compaction마다 다시 붙는다. 그래서 `amended`
    marker가 서면 재정박은 개정본을 launch command의 text를 대체하는 것으로 밝혀 싣고, 매 정지의 자기감사는
    anchor를 amended anchor라 부른다 — pointer가 아니라 어느 text가 anchor인지의 명시다(개정본은 rebalance
    turn과 재정박으로 늘 context에 있다). **brief는 skill 본문이 아니다**(결정 28과 같은 이유): 점검 지시와
    권한이 compaction 뒤에 되살아나서는 안 된다. paused loop도 받는다 — 멈춰 놓고 점검하는 운영이 있다.
    loop가 없는 session과 advisor가 종결한 anchor는 차단한다. 기각: main이 `anchor.md`를 직접 고치는 길
    (검증·기록·marker가 정지 시점의 사후 탐지로 밀린다), Stop hook이 초안 file을 집어 가는 길(거부가 보고
    뒤에 온다).
30. **anchor가 제 쉼을 선언한다 — `rest: own`의 loop는 일 뒤에 한 번 묻고, 깨울 것이 지키는 동안 쉬게 둔다.** 끝이 없는
    loop에도 할 일이 없는 때는 있다: 남은 것이 바깥의 답이나 어떤 시각뿐일 때다. 종전에는 그 정지도 hold로
    되돌려, 할 일 없는 깨움 하나가 harness의 cap까지 request 아홉을 썼고(실측 2026-12, 2.1.354) 그 뒤의 잠은
    heartbeat가 3시간마다 깨웠다 — 며칠을 쌓은 context를 그때마다 다시 읽는다. `rest: own`은 `end: own` 곁에서만
    서고, 같은 말로 같은 뜻을 싣는다: 언제 쉴지의 판단이 loop의 것이다. **전역 행동이 아니라 선언인 이유**: 정지
    입력의 monitor는 다른 plugin이 다른 까닭으로 띄운 것일 수 있다 — 그것만 보고 쉬게 하면 일을 남기고 멈춘 무인
    session이 되밀림도 heartbeat도 없이 잠든다. **답은 tool 없는 turn이다**(결정 24와 harness의 cap이 쓰는 선):
    hold가 `asked` marker를 세우고 main의 tool batch가 지우므로, marker를 만난 정지는 물은 뒤로 아무 일도 하지 않은
    정지다 — hold에 대한 답이든, 할 일 없는 event든, 사람의 한마디든 남는 물음이 없다. 일은 다시 한 번
    물음을 받는다. 규칙은 launch와 재정박의 notice가 말한다: 침묵의 뜻을 아는 main의 침묵만이 신호다(결정 14).
    **깨울 것은 harness가 세어 준다**: running `monitor`와 `session_crons`. monitor는 출력 줄마다, 그리고 어떻게 끝나든 그
    끝으로 turn을 열고 예약된 wakeup도 그렇다(`docs/research/session-wake-sources-2026.md`) — 그래서 monitor의 출처를
    가리지 않고, 자는 동안 깨울 것이 죽었는지 지켜볼 기계도 두지 않는다: 그 죽음이 깨우고, 그 turn의 정지가 다시
    센다. 깨울 것이 없으면 쉬지 않는다 — own-end loop처럼 매 정지를 붙들고 timer를 남기며, hold가 빠진 것을
    말한다. **timer는 쉴 수 있는 정지에 남기지 않는다**: arm은 stop과 나란히 도는 별도의 hook이라 marker가 아니라
    event와 anchor만의 판정(`may_rest`)을 공유하고, nonce만 새로 써서 앞선 timer를 물린다 — 일이 물음을 남긴 정지만이
    예외이고, 그 정지에서 stop은 marker를 쓰지 않아 arm이 나란히 읽어도 어긋나지 않는다. 그 조건에서 hold된 정지는 turn이
    이어져 다음 끝이 판정한다. API가 실패한 turn은 답한 것이 아니라 언제나 timer를 남긴다(결정 19). 기각: 답의
    정해진 글 — 산문을 기계 신호로 읽고, 사람의 말마다 round가 붙는다; `/ploop:off` — 일 뒤의 물음과 재정박까지
    끈다; background shell로 기다리기 — event마다 새로 띄워야 하고 그 사이를 듣지 못하며 heartbeat가 깨운다.
    **물음은 침묵 뒤에 온다** (0.77.0): 쉴 수 있는 정지는 무엇을 했든 지나가고, 일이 남긴 물음은 4분 동안 새 turn이
    열리지 않으면 온다. 이 loop에서 일은 바깥에서 오므로 물음은 loop를 미는 힘이 아니라 빠뜨린 것이 있는지의 확인이고,
    잇달아 온 일 한 묶음에 한 번이면 된다. 정지마다 물으면(0.75.0) event마다 request가 하나씩 더 들고, 화면 앞의 사람에게는
    답이 아니라 hold와 "남은 일이 없다"는 문장이 마지막에 선다. 버리지 않는 이유: 일을 남기고 멈춘 turn 뒤에는 다음 event까지
    묻는 자가 없고, 그것이 정지를 붙드는 이유다. **누가 turn을 열었는지는 가르지 않는다**: 0.76은 사람이 연 turn의 물음만
    미뤘는데, 사람의 말은 monitor로도 온다 — 엔진이 말해 주는 것은 통로이지 대화가 아니고, 모두 미루면 가를 것이 없다.
    미뤄진 물음은 heartbeat의 timer를 탄다: arm이 넘기는 간격과 nonce(`ask-`)만 다르고, 새 turn 끝이 앞선 것을 물리므로 한
    묶음에 많아야 한 번 온다. **도는 turn에는 떨어지지 않는다**: gauge가 main의 request마다 남긴 표시를 정지가 거두고, 다음
    request는 정지 hook이 끝나야 나가므로(`docs/research/turn-under-way-2026.md`), 표시가 서 있으면 마지막 정지 뒤로 main이
    움직인 것이다 — timer는 울리지 않고 물러나고 그 turn의 끝이 다시 판정한다. turn의 시작(`turn.start`)이 아니라 request인
    이유: 다른 plugin의 Stop hook이 막은 정지(tx의 sync nudge)는 새 turn 없이 이어진다. 끊긴 turn은 끝을 남기지 않아 그 물음은 다음 turn의 끝까지
    미뤄진다. gauge가 돌지 않으면 표시가 없어 물음이 도는 turn에 떨어질 수 있다: 잃는 것보다 낫다. **4분**은 짧은 쪽의 prompt
    cache(5분 — API key, 한도를 넘긴 구독)가 식기 전에 끝나는 가장 긴 대기다(runner는 분 단위로 잔다). 짧을수록 묶음이 쪼개지고,
    5분을 넘기면 그런 session의 물음은 context 전체를 제값에 다시 읽는다. **launch·재개 뒤 아무 일도 하지 않은 loop는 곧바로
    붙든다**: 그것은 일을 시킨 것이고, `/ploop:on`의 본문은 고지 한 줄이라 미루면 재개가 그만큼 서 있는다. tool batch가
    active marker — launch와 재개만이 찍는다 — 보다 뒤인지로 가른다. 기각: harness의 `idle_prompt` Notification — 60초로 정해져
    묶음을 쪼개고, 사람이 자판을 건드린 뒤로는 오지 않아 물음을 잃는다; 사람이 연 turn에만 더 긴 대기 — 가르는 기계가 되돌아오고,
    얻는 것은 읽는 사람 아래의 물음 하나가 늦게 오는 것뿐이다.
31. **쉬는 자리에서의 compaction — main이 부르고, 마지막 행위일 때만 선다.** window가 일으키는 compaction은 일의 한가운데에
    온다: 정비 지시(결정 28)가 앞서도, 잘리는 것은 그때 쥐고 있던 원문이다. 쉬는 loop에는 잃을 것이 없는 자리가 있다 — 남은 것이
    기다림뿐이고 그 전부를 memory나 파일에서 다시 이어받을 수 있을 때다. 그 자리인지는 밖에서 알 수 없다: 조용함은 반쯤 된
    변경에도, 잠깐 자리를 비운 대화에도 있다. 그래서 main에게 묻는다 — 새 물음이 아니라 침묵 뒤에 이미 가는 hold(결정 30)에
    한 줄로, context가 compaction 지점의 70%를 넘었을 때만. 70%는 owner의 운영 수치다. **너무 이른 것이 더 나쁜 실수다**: 늦으면
    window가 정비 지시와 함께 거두지만, 이르면 진행 중인 일의 원문이 사라지고 돌아오지 않는다. 모든 의심은 그래서 하지 않는 쪽으로
    기운다. 답은 침묵이 아니라 행위(`compact-at-rest`)다 — tool 없는 답은 이미 쉼을 뜻한다. 부름은 그 turn의 **마지막 행위일 때만
    선다**: 뒤따른 tool batch, background에 남은 일, 깨울 것 없는 정지, 다음 turn이 그것을 거둔다. 그래서 정비가 부름보다 먼저이고,
    부름은 남은 물음의 답이기도 하다. 문구는 "열린 일이 있는가"를 묻지 않는다: 남의 답을 기다리는 일도 열린 일이라, 그 물음은
    다시 이어받을 수 있는 자리에서도 그대로 두라는 답을 얻는다. 가르는 것은 다시 이어받을 수 있는가이고, 그대로 두어야 할 경우를
    나열하지 않아도 그 물음이 가른다(`docs/research/compaction-at-rest-2026.md`). **실행은 gauge의 것이다**: command hook에는
    compaction을 시작할 길이 없고 엔진은 `$.session.compact()`를 turn 사이에 준다. 결정 28이 early access를 받치는 자리에 두지 않은 것과
    어긋나지 않는다 — gauge가 돌지 않으면 수치가 없어 물음에 그 줄이 없고, 부름이 실행되지 않으면 loop는 쉬던 대로 쉰다. 한 turn의
    끝이 두 번 알려질 수 있어 실행 중에는 다시 부르지 않는다. **쉼을 선언하지 않은 loop에는 없다**: 거기서는 끝날 때까지 열린
    일이 있다. 기각: 사용량과 조용한 시간만 보고 밖에서 `/compact`를 치기 — 반쯤 된 변경 앞에서도 친다; 부름을 정비 앞에 두기 — 그 뒤의
    tool이 정비인지 새 일인지 기계가 가르지 못한다; 쉴 때마다 묻기 — 자리가 남은 context에서는 얻을 것이 없다.

---

## 기술 risk

설계는 성립하나 live tree 없이 unit test할 수 없던 항목들이다. 모두 **graceful degrade**한다.

1. **Stop block cap.** Claude Code는 Stop hook이 **연속** N회 종료를 막으면 강제 종료하나
   (기본 8 — 공식 hooks 문서의 8-consecutive-continuation cap, `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`로 조정 ·
   2.1.233 번들 실측 2026-08), 이 counter는 생산적 작업(tool-use) turn마다 0으로 reset된다.
   ploop은 매 round narrator relay·작업을 하므로 걸리지 않고, 무진전 bare 정지는
   failsafe(결정 14)가 cap보다 먼저(2회) 끝낸다 — cap은 backstop으로만 남는다. 제 끝을 선언한 anchor의
   loop(결정 26)에서는 cap이 침묵의 상한 그 자체다. advisor가 완수를 안 내고 main이
   무한히 **일하는** 생산적 무한 loop만 이 cap도 못 막으므로(작업이 reset) 그땐 deadline과 `/ploop:off`가 수단이다.
   같은 env가 `asyncRewake`의 wake도 상한하지만(2.1.333) heartbeat에는 닿지 않는다: 세는 것은 2초 안에 끝난
   hook의 wake뿐이고, 60초 넘게 돈 hook의 wake는 언제나 turn을 연다(2.1.335 번들의 판정 함수 — 세 시간을 자는
   heartbeat는 셈 밖이다).
2. **transcript 형식 가정.** hook은 transcript를 parsing하지 않는다(결정 4). 유일한 의존은
   **transcript가 line 단위 append-only라 line 번호가 안정적**이라는 것 하나다(compaction도 append) —
   형식 field가 아니라 파일 구조이고, slice cut이 그것을 딛는다. harness의 request 기록 row(2.1.300 —
   system prompt·tool·parameter의 사본, transcript byte의 4분의 1)는 line의 첫머리로 걸러낸다: 여전히 line
   cut이다. 어긋나면 slice는 "넓게"로 degrade한다.
3. **main의 지시 순응도 — risk로 취급.** main이 directive의 narrator relay를 빼먹거나(무서사 round로
   degrade) 완수 없이 소집을 영영 미룰 수 있다(생산적 무한 loop — risk 1과 동일 상한: deadline·off).
   bare 무응답 1회는 권한 고지 + 비상구 공개로 재유도되고 2연속이면 failsafe가 무결하게 닫는다(결정 14).
4. **PreToolUse 발동·session 일치** — rate limit과 provenance 제1 소스는 PreToolUse가 main의 Agent
   호출에 발동하고 session_id가 Stop과 같아야 성립한다. 미발동이면 rate limit은 사라지지만 verdict는
   제2 소스(SubagentStop 관측)로 살아남아 loop가 정상 종결 가능하다 — 두 소스가 모두 표류하면
   advisor 산출이 전부 무provenance로 기각되어 loop는 deadline·`/ploop:off`까지 달린다(수동 재개
   무손상). 독립 hook 2개의 동시 표류만이 이 경로라 수용한다.
5. **SubagentStop `agent_type`은 공식 문서상 plugin agent에 scoped(`ploop:advisor`)다** —
   이 repo의 실측은 bare(`advisor`)도 기록한 바 있어 2형 matching으로 관용한다(PreToolUse의
   `subagent_type`은 scoped 정확 일치). 표류하면 in-flight marker가 leak해 stuck-active가 되고
   `/ploop:on`이 복구한다(결정 13의 수용 trade-off와 동일 경로).
6. **gauge의 interface는 early access다** — hooks module의 표면(`turn.step`과 그 응답의 `usage`,
   `turn.complete`, `$.session.usage()`의 `autoCompactThreshold`, `$.process.hookEnv()`, `$.session.id()`, `$.fs`)은 release
   사이에 예고 없이 바뀔 수 있고 원격·정책으로 꺼질 수 있다. 어긋나면 gauge는 표시를 남기지 않고 정비
   지시는 관측으로 degrade한다 — 첫 cycle의 지시가 요약 계산이 시작된 뒤로 밀리고, 그 뒤 cycle은 한
   request 늦는다. 쉼을 선언한 loop의 물음은 도는 turn에 떨어질 수 있다(결정 30). loop의 정지·감사·재정박은 command
   hook의 것이라 닿지 않는다(결정 28). **plugin 하나에 module은 하나다**: `modules`의 둘째 항목은 plugin 전체의 load를
   거부당하고(실측 2.1.354), 한 file은 통째로 검사돼 한 줄이 어긋나면 그 일이 모두 함께 멎는다. 같은 표면은
   합쳐진 settings를 읽고(`$.settings.read`) agent를 띄우는(`$.agent.spawn`) 길도 주지만 들이지 않는다: 꺼졌을 때 loop의
   순서가 달라지는 자리에 early access를 두지 않는다. 실행하는 것은 하나, main이 부른 compaction이다(`$.session.compact` —
   결정 31): 꺼져도 쉬는 loop는 쉬던 대로 쉰다.


---

## 수용한 한계

- **loop.log는 무상한 성장한다** — advisor가 감사마다 log 전문을 action-history로 읽으므로 월 단위
  loop에서 비용이 누적된다(narration이 이미 압축본이라 원본 transcript보다 한 자릿수 작지만 무상한은
  같다). windowing은 관측 후 별도 작업이다.
- **중간 과정의 외부 감사는 자발 소집에 의존한다** — per-round 소집 폐지(결정 22)로 요구사항 오독은
  완수 주장 시점에야 확실히 걸리고 그때의 수정 비용이 최대다. per-round 감사의 순가치가 실측 음수라
  수용했고, 완화는 자발 중간 감사와 deadline이다.
- **flight recorder의 완전성은 main의 narrator 순응에 의존한다** — relay 누락 round는 무서사로
  남는다(log에 구멍, anomaly 아님).
- **소집 round 자신의 서사는 그 감사의 입력에 없다** — narration은 직전 round까지다(1-stop 지연,
  결정 4). transcript에만 있는 증거(같은 round의 반박·채팅 납품)는 다음 감사에야 닿는다 — 상태
  실측이 1차 증거라 수용하며, 실패 방향은 재지적으로 인한 여분 round다.
- **session hard-death에는 drain notice가 닿지 않는다** — candidates의 종료 protocol 운반체는 종료
  notice뿐이라, process가 죽으면 잔량은 memory에 남되 drain 지시는 오지 않는다. 재개(`/ploop:on`)한
  loop가 이어받고, 재개되지 않으면 loop와 함께 죽는다 — "수시로 비워라"(launch rules)가 손실 창을
  bound한다.
- **memory의 내용은 기계가 검증하지 않는다** — 낡거나 틀린 기억은 compaction 뒤의 main을 그
  방향으로 이끈다. 최신화는 launch rules가 세운 main의 규율이고(결정 27), 기계는 compaction 앞에서
  그것을 상기시킬 뿐이다(결정 28). 작업 환경의 정리도 같다 — 무엇이 치워졌는지 기계는 보지 않는다.
- **정비 지시는 compaction을 기다리게 하지 못한다** — 지시와 compaction 사이는 6만 token의 폭이고,
  disk의 답이 한 request 뒤지는 만큼 한 tool batch 늦을 수 있다. 한 batch가 그 폭을 건너뛰거나, 그
  model의 첫 compaction인데 요약이 미리 계산되지 않으면 지시는 제때 닿지 않는다 — 닿더라도 요약 뒤에
  남는다. 정리가 그 폭을 다 쓰면 memory 최신화가 compaction에 잘린다 — 그 몫도 요약 지시가 받는다(실전의
  자동 지시 뒤에는 폭이 넉넉히 남았다 — owner 관측 2026-12). idle compaction에는 닿지 않는다: 쉬는
  agent에게는 tool batch가 없다. 그 cycle은 요약 지시가 받는다(결정 28). 막아서 기다리게 하는 길은 session을 잃을 수 있어 닫았다.
- **orchestrator 정체성의 재주입은 launch 본문 re-inject 1겹이다** — anchor의 3겹 정박과 비대칭.
  compaction 후 정체성 표류는 관측 항목이다.
- **background가 상시 점유되면 advisor가 소집되지 않는다**(결정 16의 뒷면) — 위임 파도가 영원히
  비지 않는 운용에는 기계 보장이 없다. rules의 파도-정지 rhythm이 자연 유도하는 것으로 수용한다.
- **candidates 잔량 판정은 감사 시점 단면 snapshot이다** — advisor는 queue의 추이를 갖지
  않는다. 표면화의 근거는 "쌓여 있고 처리되지 않았다"뿐이고 그 이상의 판단은 main 몫이다.
- **worker 내부 행위는 advisor에 비가시다** — narrator는 main transcript(지휘·주장)만 서술한다.
  결함이 아니라 신뢰 model의 이동이다: 산출의 판정은 관측이 아니라 gate(독립 검증·CI)가 소유한다.
- **제 끝을 선언한 loop에는 감사도 flight recorder도 없다** — 끝이 loop 밖에 있다는 anchor 작성자의
  선언이 그 대가를 진다(결정 26). 기록은 anchor와 `[[ Stall ]]`뿐이라 docent는 그 loop의 행로를
  transcript로 재구성한다.
- **쉬는 loop는 말로만 답한 일을 붙들지 않는다** — 쉼을 선언한 loop가 일이 필요한 event에 tool 없이 답하면 그
  정지는 지나간다(결정 30). 다시 묻는 길은 사람의 말마다 round를 붙인다. 살아 있으나 이 loop의 기다림을 듣지 않는
  monitor도 기계는 가리지 못한다. 일을 남기고 멈춘 loop는 4분 늦게 붙들리고, turn이 그보다 촘촘히 이어지는 동안에는 물음이
  오지 않는다 — 그 turn들이 loop를 깨워 두고 있다. 정지 입력에 없는 깨움(channel·다른 session의 message)은 세지 못한다 — 그것만으로
  깨는 loop는 예약된 wakeup 하나를 곁에 둔다.
- **재정박이 hook 출력 cap에 닿는 anchor 길이는 앞에 실리는 배달만큼 줄어든다** — 0.57.3이 통째로 싣던
  9,576–9,863자 anchor(당시 queue 경로 기준)가 0.58부터 첫 2,000자 미리보기로 닿고, 0.59의 memory 주소
  한 줄이 그 경계를 그만큼 더 내린다; 앞에 실린 notice·주소는 그
  안에 남고 anchor는 re-attach된 skill 본문이 나르므로, notice를 둘째 `SessionStart(compact)` entry로 떼지
  않는다(결정 26).
- **docent의 해설은 기록 기반 추론이다** — 기록에 없는 "왜"의 재구성은 오귀속할 수 있다. 교리의
  관측/추론 구분·round 인용이 그 경계를 표시하고, compaction 이후에는 main도 그 기억을 갖지 않으므로
  기록이 최선의 증인이라는 전제는 advisor loop와 공유한다.
- **주간 한도에 선 loop는 heartbeat가 깨우지 못한다** — 그 한도에서 turn이 끝나면 harness가 `/rate-limit-options` 메뉴를 띄우고,
  메뉴가 떠 있는 동안 `asyncRewake`의 wake는 배달되지 않는다(실측 2026-12, 2.1.358). 사람이 메뉴를 닫아야 밀린 wake가
  닿는다. harness가 주는 답은 `CLAUDE_CODE_RETRY_WATCHDOG` — turn이 끝나지 않고 reset까지 기다린다 — 이고, 켜는 것은
  운영자다: 사람이 앉은 session이 한도에서 보는 것도 함께 바뀐다.
- **무인 session으로 돌아온 사람도 guard를 받는다** — 질문·승인 요청이 deny되고(결정 25), Manual처럼 묻는
  mode로 `--resume`하면 모든 권한 요청이 deny돼 session을 사실상 쓸 수 없다. 무인 판정은 session
  단위라 사람의 작업은 새 session으로 한다. deny는 안전 방향이라 해악은 불편에 그친다.
- **지난 session 기록은 GC 없이 축적된다** — disk의 기록은 무상한 성장한다. 열거는 launch
  directory 범위로 좁아졌고 완료 anchor는 flag로 제외 가능하지만, 기록 자체의 windowing·정리는
  관측 후 별도 작업으로, loop.log 성장과 같은 계열의 한계다. memory도 같다 — launch도 종료도 지우지
  않는다(결정 27).

---

## 언어와 prompt

언어 정책은 repo 전역 규약이다 — 정본은 root [ARCHITECTURE.md](../../ARCHITECTURE.md)의
언어·prompt 정책 절. ploop 특이사항만 남는다: agent·skill prompt와 advisor instruction은
단일 `.md`이고, hook 주입 message(round directive)는 `prompt.py`가 조립한다(영어 — 코드 발신 lane).
worker 위임 prompt의 영어 규칙은 launch rules가 세운다. 감사 보고·narration은 한국어로 남는다:
main·소유자가 `loop.log`로 읽고 narration은 사용자 발화를 원문 보존한다.

---

## 파일 map

```
ploop/
├── .claude-plugin/plugin.json        # manifest
├── agents/                           # loop tier(advisor·narrator — 둘 다 main이 depth 1로 직접 호출)
│   ├── advisor.md                    # 완수 auditor 역할 + 5-section 읽기 순서 (Write: 보고→advice.md)
│   └── narrator.md                   # round slice 파일 → round 서사 (Read: round.jsonl · Write: narration→narration.md)
├── prompts/instruction.md            # advisor 완수 판정·보고 지침 (anchor 좌표 의무·종결 token 2종)
├── skills/define-mission/SKILL.md    # /ploop:define-mission — 목표(goal) anchor 작성 (loop와 비연결, 수동 handoff)
├── skills/define-purpose/SKILL.md    # /ploop:define-purpose — 목적(purpose) anchor 작성 (loop와 비연결, 수동 handoff)
├── skills/docent/SKILL.md            # /ploop:docent — 기록 해설 교리 (read-only 질의 표면, 별도 session)
├── skills/launch/SKILL.md            # /ploop:launch — orchestrator rules + 응고 계약 + anchor handoff (anchor 저장·활성화·loop 종류의 notice는 launch hook)
├── skills/off/SKILL.md               # /ploop:off — 일시정지 조용한 고지 (일시정지는 off_command hook)
├── skills/on/SKILL.md                # /ploop:on — 재개 확인 고지 (재개·정규화는 on_command hook)
├── skills/prepare-compact/SKILL.md   # /ploop:prepare-compact — compaction 앞 정비: 작업 환경 정리와 memory 최신화 (지시는 prepare_command hook이 배달)
├── skills/rebalance/SKILL.md         # /ploop:rebalance — 중간 점검과 anchor 개정 (brief는 rebalance_command hook이 배달)
├── hooks/hooks.json                  # UserPromptExpansion(launch·off·on·prepare-compact·rebalance) + SessionStart(compact) + PreCompact + PreToolUse(Agent·EnterPlanMode) + PostToolBatch + PermissionRequest·Elicitation·Notification(guard) + Stop(gate + asyncRewake heartbeat) + SubagentStop · `modules`(gauge.ts)
├── hooks/gauge.ts                    # hooks module — 엔진만 아는 것에 표시를 남기고(compaction 지점에 다가선 agent, 도는 turn, 차 가는 context) main이 부른 compaction을 실행한다 (early access interface, 결정 28·30·31)
├── tsconfig.json                     # gauge.ts의 type check — 엔진이 plugin folder에 까는 타입을 가리킨다
├── bin/ploop-hook                    # uv 가용성 check wrapper + heartbeat의 3h 상주(sh가 1분씩 자며 대체되면 물러난다 — uv는 exec돼도 상주) + armed 아닌 session의 tool batch를 uv 이전에 끝냄
├── src/                              # hook 구현 (runtime 의존성 없음)
│   ├── main.py                       # hook entrypoint(stop·pre_tool_use·heartbeat_arm·heartbeat_fire·subagent_stop·guard·reanchor·remember·compact_note·post_tool_batch·prepare_command·rebalance_command·launch·off_command·on_command) + CLI entry(amend_anchor·compact_at_rest)
│   ├── docent.py                     # docent resolver — session 열거·기록 경로 해석 (read-only, `docent` console script)
│   ├── state.py                      # Workspace(session 파일 경로의 단일 창구) + 5field ledger(advice_history·round_start_line·anomalies·phase·round) + phase 상수 · preserve-by-default load/저장
│   └── prompt.py                     # anchor frontmatter(deadline·end·rest·memory) + audit-history format + standing directive 조립(narrator·advisor verbatim 호출·deadline 양방 배달) + loop 종류의 notice·hold
└── tests/                            # 구현 독립 (stdin/stdout/disk 구동)
```
