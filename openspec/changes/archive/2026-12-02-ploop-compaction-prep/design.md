# Design — ploop-compaction-prep

## Context

동기는 proposal.md의 Why, 실측 전부는 `docs/research/compaction-gate-2026.md`. 설계를 구속하는 사실:

- PreCompact hook은 compaction을 막을 수 있으나, local session에서는 request가 compaction 없이 나갈 수 없는
  시도에서도 차단이 존중되어 그 request가 실패하고, hook의 input은 그 경우를 구분하지 못한다.
- hook의 input에는 context 크기도 auto-compact 지점도 없다. window의 해석은 flag·env·model별 설정·전역
  설정·`auto` 순이다.
- harness는 요약을 배경에서 미리 계산할 수 있다. 그때 PreCompact는 계산을 시작할 때 한 번 fire하고, 요약이
  context를 대체할 때는 fire하지 않는다. 시작 지점은 version·window·agent 종류에 따라 compaction 지점의 수만
  token 앞부터 바로 그 지점까지 움직인다.
- transcript는 대화를 뒤따른다: row는 만들어진 뒤 100ms 안에 disk에 닿으므로, tool batch 직후의 hook이 읽는
  마지막 답은 대개 한 request 전의 것이고, compaction 직후에는 compaction이 가져간 답이다.
- 호출된 skill 본문은 compaction마다 다시 붙는다. hook의 context는 요약에 섞여 사라진다.
- SubagentStop은 subagent의 turn의 끝이다. 재개된 subagent는 context를 그대로 쥔다.

## Goals / Non-Goals

**Goals:**

- compaction 직전의 agent가 원본 context를 쥔 채로 memory를 고칠 기회 — 사람 없이.
- 어떤 설정에서도 session을 위험에 빠뜨리지 않는다.

**Non-Goals:**

- 정비의 완료 보증 — 붙들지 않으므로 보증할 수 없다.
- idle compaction 전용 장치 — 요약 지시가 받는다.
- memory의 내용 검증.

## Decisions

### D1. 붙들지 않는다 — runner까지

차단으로 버는 시간은, window를 한계에 맞춘 session에서는 request 실패와 맞바꾼 것이다. "한 번만 막기",
"token 예산만큼 막기"도 같은 벽을 만난다 — 막는 시도가 나갈 수 없는 시도인지 hook은 모른다. PreCompact에서
exit 2는 차단이고 `uv`의 자체 실패도 exit 2이므로, runner는 두 compaction entry의 exit를 무엇이든 0으로
바꾼다.

### D2. 기준은 compaction이 끝난 자리에서 읽는다 — `thresholds.json`

PreCompact의 시점은 compaction 지점이 아니다(미리 계산되는 요약). 그래서 PreCompact는 "window가 이 agent를
compact하는 중"이라는 표시(`compacting_{agent}`)만 남기고, 그 compaction 뒤의 SessionStart(`compact`)가 표시를
보고 transcript의 마지막 답을 그 model의 기준으로 적는다 — 그 답은 compaction이 가져간 context의 크기이고,
이미 disk에 있다. 표시는 `trigger: auto`이고 transcript가 방금(1800초 안) 쓰였을 때만 선다: idle
compaction은 마지막 request 54분 뒤에 오고, manual은 trigger로 걸러지며 앞서 선 표시를 거둔다. 설정이
바뀌면 다음 compaction이 다시 가르친다. 설정 해석으로 채우지 않는다(해석의 사본은 release마다 낡는다).

### D3. reading은 transcript의 마지막 답, 경계까지만

마지막 assistant row의 `message.usage` 네 값의 합. tail 1MB를 뒤에서부터 찾는다. compaction boundary row를
먼저 만나면 reading은 없다 — 그 앞의 답은 사라진 context의 것이다. 읽히지 않으면 `None`이고 아무것도
보내지 않는다. disk의 답은 한 request 뒤지므로 지시는 그만큼(한 tool batch) 늦는다: 기준도 같은 도구로
읽으므로 어긋남은 한 batch를 넘지 않는다.

### D4. 폭은 6만 token

owner의 운영 수치다: 1M window에서 compaction까지 6%가 남았을 때 정비를 시키는 것이 가장 좋았다. 비율이
아니라 절댓값으로 둔다 — 정비에 드는 분량은 window와 함께 줄지 않는다. 붙들지 않는 설계에서 폭이 곧 준비
시간이다.

### D5. 운반은 PostToolBatch의 additionalContext, cycle에 한 번

batch마다 한 번, 다음 request 직전에 그 agent의 context로 들어간다. subagent 안에서도 fire하고 `agent_id`를
싣는다. 보내는 조건은 둘 중 하나다: reading이 기준의 폭 안에 들었거나, `compacting` 표시가 서 있다. 뒤의
것은 그 model의 첫 compaction이 주는 유일한 예고이고, 요약이 미리 계산될 때만 여유가 있다. `briefed_{agent}`
marker를 배타 생성(`claim`)으로 잡아 한 번만 보낸다. 두 marker는 그 agent의 compaction(SessionStart
`compact`)과 launch가 지운다 — SubagentStop은 지우지 않는다.

### D6. 요약 지시는 매 compaction에

PreCompact의 stdout. 지시가 닿은 cycle에는 낼 것이 적고, 닿지 못한 cycle에는 그것이 전부다. memory의 경로를
요약에 적게 한다: main은 재정박이 경로를 되돌려 주지만 subagent에게는 요약이 유일한 길이다.

### D7. armed 아닌 session의 tool batch는 uv 이전에 끝난다

PostToolBatch는 matcher가 없어 모든 session의 모든 batch에 fire한다. runner가 stdin 첫머리의
`session_id`로 `{session}_active`를 확인해, 없으면 python 없이 끝낸다(실측: 4ms 대 48ms). 첫머리가 예상과
다르면 python으로 넘긴다 — 느려질 뿐 틀리지 않는다.

### D8. skill 본문은 비운다

지시는 `prepare_command` hook이 context로 배달한다. 본문에 실으면 compaction 뒤에 다시 붙어 "compaction이
가깝다"가 거짓으로 남는다.

## Risks / Trade-offs

- [지시와 compaction 사이에 준비가 끝나지 않는다] → 요약 지시(D6). 수용한 한계로 정본에 적는다.
- [요약이 미리 계산되지 않는 첫 compaction] → 표시와 compaction 사이에 여유가 없어, 지시가 닿더라도 요약 뒤에
  남는다. 그 cycle은 요약 지시가 받고, 다음 cycle부터 기준이 있다.
- [transcript 형식이 표류한다] → reading이 `None`이 되어 지시가 사라질 뿐이다. boundary row를 못 알아보면
  compaction 직후에 지시가 한 번 일찍 나간다. audit-harness-deps 대상.
- [1MB를 넘는 row(image 결과)가 마지막 답을 가린다] → 그 batch는 reading이 없다. 다음 batch가 읽는다.
- [armed loop의 모든 tool batch에 python 한 번(약 50ms)] → 수용.
