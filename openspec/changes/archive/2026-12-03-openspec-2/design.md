# Design — openspec-2

## Context

조사(2026-12-03, release note·CHANGELOG 대조와 1.7.0·2.3.0의 직접 실행)의 결론: 2.3.0은 tx가 쓰는 flag와
JSON field를 하나도 지우지 않았다(field는 늘기만 했다). 바뀐 것은 `--strict`가 거부하는 것과 Node 하한이다.

## Decisions

1. **spec을 고치고 pin을 올리는 일은 한 PR이다.** CI는 PR이 싣고 온 workflow 파일로 돈다 — pin만 올리면
   red이고, spec만 고치면 옛 CLI로 검증된다.
2. **긴 requirement는 REMOVED + 새 이름의 ADDED로 나눈다.** 2.3.0은 scenario를 덜어내는 MODIFIED를
   거부하고(archive가 scenario를 조용히 버리지 못하게 하는 규칙), 한 이름이 한 delta의 ADDED와 REMOVED에
   함께 서는 것도 거부한다. 그래서 나뉜 조각은 전부 새 이름을 갖는다. scenario 본문은 script로 원문 그대로
   옮겼고, 옛 requirement의 모든 scenario가 정확히 한 번 배정됐음을 그 script가 검사했다.
3. **뜻은 바꾸지 않는다.** 예외 둘: `External CLI provisioning`의 Node 하한(코드는 이미 22였고 이제
   22.20이다 — spec이 뒤처져 있었다)과 `INSTALL.md는 init 공개의 home이다`에 더한 `autoCompactWindow`
   (init이 2026-12-03부터 쓰는 값). 줄이느라 requirement에서 뺀 세부는 그것을 이미 말하는 scenario에
   있거나(completion-gate의 수렴 세부), scenario에 한 줄로 옮겼다(wake-integrity의 notice 내용). 나뉜 조각이
   scenario를 하나도 갖지 못한 곳에는 본문의 규칙을 scenario로 적었다(docent의 빈 flag).
4. **archive 충돌 guard를 지운다.** 1.7.0은 spec을 쓴 뒤 archive folder 충돌로 실패했다 — guard가 그 앞을
   막았다. 2.3.0은 쓰기 전에 거부한다(실측: 충돌 시 `openspec/specs`가 그대로다).
5. **apply의 gate는 `instructions apply`의 `state`다.** 1.7.0의 미완 출력은 upstream skill 이름을 실어,
   skill이 `status`로 먼저 판정해 그 분기를 피했다. 2.3.0의 `blocked`는 빠진 artifact와 CLI command만
   싣는다.
6. **남기는 것**: root guard(`new change`는 여전히 scaffold 없는 repository에 root를 만든다)와 archive
   skill의 task gate(CLI는 여전히 미완 task로 archive한다) — 둘 다 2.3.0에서 실측.
7. **들이지 않는 것**: `lifecycle:` hook, global skill·`--scope`, standalone binary — agent 지시의 층은
   tx의 것이고, 결합은 설치 없는 `npx` 호출이다. `validate --archived`는 task 없는 change를 잡지 못해
   gate를 대신하지 못한다.

## Risks

- upstream은 `openspec archive`의 결정론적 spec merge를 maintenance mode로 두었다(2.3.0). tx가 딛는
  자리다 — major를 넘는 pin 이동 전에 그 귀결을 확인한다(MEMORY.md의 seam 계약에 적었다).
- seed가 workflow를 덮어쓰는 다른 repository의 CI가 red가 될 수 있다 — release note와 owner 보고로 알린다.
