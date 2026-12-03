# Design — harness-follow

## Context

두 방향의 조사(changelog 2.1.284–2.1.335 → kit, kit이 기록한 한계 → 공식 문서)가 낸 주장을 하나씩 원문과
실측으로 다시 확인했다. 이 change는 그 가운데 **drift** — kit이 바뀐 동작에 기대는 자리 — 만 고친다.
새 표면을 들이는 일(marketplace의 `renames`, plugin workflow, `Interrupt`의 사용)은 각자의 change다.

확인한 것: settings reference(`alwaysThinkingEnabled` — "`true`: no effect"), hooks reference(Stop input의
`background_tasks`·`session_crons`, `command_args` 문자열), mcp(task의 완료 알림), tools reference(Monitor의
기한), env-vars(`CLAUDE_CODE_SESSION_ID`), sub-agents(대화형 session은 subagent를 기다리지 못한다),
interactive-mode(usage limit 자동 재개 3회·24시간), sessions(transcript의 자리). 실측(2.1.335): command hook의
환경에 `CLAUDE_CODE_SESSION_ID`가 있고 stdin의 값과 같다; 사람의 ESC에 `Interrupt:user`가 오고 Stop은 오지
않는다; foreground 호출에서 `nohup … &`로 띄운 process는 호출 뒤에도 산다(ppid 1).

## Goals / Non-Goals

**Goals:** 주입되는 문구와 gate가 오늘의 harness에 대해 참일 것. launch가 loop의 성립과 무관한 key로 거부하지
않을 것.

**Non-Goals:** fork mode를 꺼서 동기 호출을 되찾는 것(session 전체의 fork가 사라지고 요구가 하나 는다 —
background 경로는 이미 gate가 받는다). `Interrupt`의 사용. compaction 요구의 재설계(project의 선언은 user
scope의 `false`를 이기므로 그 검사는 효과가 있다).

## Decisions

1. **thinking은 요구에서 빠진다 — "not false"로 약화하지 않는다.** kit이 쓰는 model은 항상 생각하고, 요구는
   loop가 그것 없이는 서지 못하는 것만이다(idle compaction 때 세운 기준).
2. **`MCP task`는 문서를 근거로 gate한다.** 이 타입을 실측하지는 않았다. 근거는 hooks reference의 label과 mcp
   문서의 완료 알림이고, 어긋나도 잠은 heartbeat가 상한한다.
3. **끝나지 않을 process의 자리는 session 밖이다.** background shell은 gate가 그 종료를 기다리고 Monitor의
   감시는 30분에 끝난다 — 남는 차선은 detach다. rule은 그 사실만 말한다.
4. **fast path는 환경변수가 없으면 python으로 넘어간다** — 종전의 "모양이 다르면 python이 정한다"와 같은
   실패 방향이다.
5. **`encodes`(기록 없는 옛 session의 경로 대조)는 그대로 둔다.** drift가 아니다 — 지금의 loop는 launch가 남긴
   기록으로 판정된다.

## Risks / Trade-offs

- directive에서 param을 빼는 것은 매 round의 문구를 바꾼다. → 실제 loop(launch → narrator → advisor → 종료)로
  확인한다.
