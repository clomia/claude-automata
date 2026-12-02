# Design — harness-audit

## Context

실측은 `docs/research/bare-stop-signal-2026.md`. 설계를 구속하는 사실:

- transcript의 turn당 line 수는 tool 사용 여부를 더는 가르지 못한다(2.1.300의 request 기록 row).
- harness의 stop-block cap은 "Claude가 tool을 부를 때마다" reset된다 — 공식 문서가 말하는 진전의 기준이다.
- PostToolBatch는 tool batch마다 한 번 fire하고 subagent의 것은 `agent_id`를 싣는다. ploop은 이미 이
  event에 hook을 두고 있다(결정 28) — armed가 아닌 session은 runner가 python 이전에 끝낸다.
- file의 mtime은 coarse clock이다: 수 ms 안의 두 쓰기는 같은 값을 받는다.

## Goals / Non-Goals

**Goals:**

- bare 판정이 harness의 transcript 형식에서 독립한다.
- 판정 장치가 죽었을 때의 방향은 인내다 — loop가 잘못 끝나지 않는다.

**Non-Goals:**

- bare 정지의 정의를 바꾸는 것 — "tool 활동 없는 무응답 정지" 그대로다.
- transcript reading의 제거 — compaction 정비(결정 28)의 reading은 남는다.

## Decisions

### D1. marker의 mtime을 audit token의 mtime과 견준다

token은 arm마다 다시 쓰이고, bare·working을 가르는 가지는 token이 소비되지 않은 가지다 — 그 가지에서
token의 mtime이 곧 arm 시각이다. 그래서 "arm 이후 batch가 있었나"는 mtime 둘의 비교로 끝난다: 지울
것도, ledger에 더할 것도 없다. 같은 값은 working으로 읽는다(coarse clock — 실제 간격은 초 단위다).

### D2. marker가 없으면 판정하지 않는다

PostToolBatch가 어떤 이유로든 fire하지 않는 harness에서는 marker가 한 번도 생기지 않는다. 그때 모든
round를 bare로 읽으면 loop가 두 round 만에 끝난다. 없음은 "알 수 없음"이고 working이다.

### D3. entry 하나가 두 일을 한다 — `post-tool-batch`

tool batch마다 python을 두 번 띄우지 않는다. main의 batch면 marker를 찍고, 이어서 compaction 정비의
판정을 한다. entry의 이름을 event에 맞춘다.

### D4. request 기록 row는 첫머리로 거른다

`{"type":"api-request`로 시작하는 line(api-request·api-request-blob·api-request-shape)을 slice에서
뺀다. 대화 row는 `{"parentUuid"`로 시작한다. 허용 목록이 아니라 제외 목록이다 — 형식이 표류하면 slice는
넓어질 뿐이다.

### D5. `engines`는 검증된 버전을 말한다

`>=2.1.334`: live 검증이 이뤄진 버전이다. 네 manifest가 같은 범위를 말하고 root test가 그것을 묶는다 —
한 release의 plugin들이 서로 다른 client에서 load되지 않게. 범위 밖의 client는 맞는 마지막 release에
머문다(harness의 동작). `network.hosts`는 싣지 않는다: 선언일 뿐 강제가 아니고, uv·gh·npx가 닿는 host를
plugin이 보증할 수 없어 목록이 참일 수 없다.

## Risks / Trade-offs

- [PostToolBatch가 main의 batch에 fire하지 않는 경로] → 그 round가 bare로 읽힌다: 고지 한 번, 다음 working
  정지에 reset. marker가 한 번도 없었다면 판정 자체를 하지 않는다(D2).
- [`engines`가 최신 client를 놓친 사용자를 새 release에서 뺀다] → 전제 그대로다. 그 사용자는 이전 release로
  계속 동작한다.
