# Design — ploop-memory

## Context

동기는 proposal.md의 Why. 설계를 구속하는 현재 상태:

- ploop의 상태는 전부 repo 밖이다(root ARCHITECTURE의 접면 계약). hook이 소유하는 것은 data dir에,
  agent가 `Write`하는 handoff 둘(advice·narration)과 candidates는 system temp에 있다 — temp를 고른 이유는
  auto mode에서 보호된 `~/.claude` 아래 Write가 classifier에 막히기 때문이었다.
- 2026-09부터 loop는 bypassPermissions 전용이다(ploop 결정 18·25).
- candidates의 주소는 기계가 배달한다 — launch turn, compaction 재정박, 매 정지(결정 21).
- 기억 model(root MEMORY.md): 장기기억은 git 추적 text뿐이고 tx가 유일한 gate다. gate를 지나지 않은
  것은 loop와 함께 죽는다.

## Goals / Non-Goals

**Goals:**

- loop가 compaction과 재부팅을 넘어 들고 갈 것의 자리 하나, 그 주소의 결정론적 배달.
- 기억 model은 그대로 — memory는 작업기억이고 승격의 문은 여전히 candidates → tx다.

**Non-Goals:**

- memory의 구조·schema·색인·검색 도구 — mission마다 다르다. plugin이 결정론으로 줄 수 있는 것은 자리와
  주소뿐이고, query가 필요한 loop는 main이 저장소를 만든다(Python stdlib에 `sqlite3`가 있다).
- memory의 최신성 보증 — compaction 직전의 정비는 후속 change가 다룬다.
- 지난 session memory의 정리(GC) — loop.log와 같은 계열의 수용한 한계.

## Decisions

### D1. 자리는 data dir의 `{session}_memory/`다

- **system temp 기각**: 재부팅·temp 청소에 사라진다 — 수 주짜리 loop보다 짧다.
- **repo 안 gitignored 경로 기각**: `git clean`에 지워지고, worktree마다 경로가 갈리며, tx close의 잔여
  판정에 걸리고, "loop는 repo를 오염하지 않는다"는 접면 계약을 흐린다.
- **XDG state 등 제3의 자리 기각**: plugin 상태는 자기 data dir에만 산다(root ARCHITECTURE).
- data dir는 보호된 `~/.claude` 아래다. bypass 전용이라 문제가 없다 — **실측 2026-12-02, Claude Code
  2.1.334**: scratch project의 bypass session에서 `~/.claude/plugins/data/` 아래로 Write·Edit·Bash 쓰기와
  general-purpose subagent의 Write를 시켰고, 기록 hook(PermissionRequest·PermissionDenied)에 0건이
  찍히며 전부 성공했다. 공식 permission-modes 문서의 protected-path 표도 bypassPermissions를
  `Allowed`로 적는다.

### D2. 기계는 memory를 읽지도 고치지도 지우지도 않는다 — queue만 예외

memory의 가치는 main이 정한 형태에 있다. 기계가 손대는 순간 형태가 계약이 된다. queue는 기계가 비어있음을
읽고(advisor 조건부 라인) launch가 비우는, 이미 계약인 파일 하나다.

### D3. relaunch는 memory를 보존한다

같은 session의 relaunch는 같은 context 계보다 — 이전 기억은 여전히 그 main의 것이다. 삭제는 비가역이고,
보존이 틀린 경우(전혀 다른 mission)의 비용은 main이 낡은 파일을 걸러 내는 것이다. queue는 지금처럼
launch가 비운다 — 이전 anchor의 후보가 새 anchor의 advisor 입력에 새지 않게.

### D4. 주소는 한 함수가 두 줄로 낸다

`format_memory_notice` — memory 줄, 그 아래 queue 줄. launch notice·재정박·directive·hold가 같은 문자열을
싣는다. 재정박은 notice와 주소를 anchor 앞에 두므로 2,000자 미리보기 안에 남는다. 문구는 "Your loop
memory"다: live 검증(2026-12-02, 2.1.334, auto memory가 켜진 scratch project)에서 모델이 hook이 준 경로와
system prompt의 auto memory directory를 스스로 구분해야 했다 — 맨 "memory"는 harness의 내장 개념과 겹친다.

### D5. advisor 입력에는 싣지 않는다

advisor는 anchor 좌표로 상태를 실측한다. memory는 main의 서사다 — 증거가 아니다(결정 22).

### D6. memory 이전의 loop는 정지에서 수렴한다

정지마다 `adopt_memory`: directory를 만들고, temp의 옛 주소에 있는 queue를 memory의 queue 뒤에 이어 붙인
다음 지운다 — 조건 없이, 매 정지에. background gate가 붙든 정지는 아무것도 돌려주지 않아(exit 0) agent가
새 주소를 모른 채 옛 주소에 더 쓸 수 있고, 한 번만 옮기는 규칙은 그 뒤의 후보를 temp에 남긴다(verify가
실 wrapper로 재현). launch는 reset 뒤에 부르므로 이전 anchor의 temp queue는 새 loop로 넘어오지 않는다.
실패는 삼킨다 — hook은 session을 깨지 않고, 다음 정지가 다시 시도한다.

## Risks / Trade-offs

- [loop 도중 bypass를 벗어나면 memory 쓰기가 권한 요청이 되고 guard가 deny한다] → bypass는 launch·on의
  전제이고, 벗어난 session은 이미 불능이다(결정 18). memory만의 새 실패가 아니다.
- [plugin을 uninstall하면 data dir와 함께 memory가 사라진다] → loop 기록 전부가 같은 운명이다.
- [낡은 memory가 compaction 뒤의 main을 틀린 방향으로 이끈다] → launch rules의 규율 한 줄. 구조적
  대응(compaction 직전 정비)은 후속 change.
- [memory가 무상한 자란다] → 정리는 관측 후 별도 작업.
