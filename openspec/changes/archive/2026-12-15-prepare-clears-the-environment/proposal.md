# prepare-clears-the-environment

## Why

긴 mission은 작업 흔적을 남긴다 — 끝난 agent, 떠 있는 process, 임시 파일, worktree, branch. 그 가운데 무엇이 아직
쓰이고 무엇이 죽었는지는 그것을 만든 context만 안다. compaction이 그 context를 가져가면 까닭을 모르는 흔적만 남고,
다음 context는 지울 근거가 없어 그대로 둔다. 그래서 흔적은 compaction을 거칠 때마다 쌓이기만 한다.

정비 지시(결정 28)는 context를 잃기 직전의 agent에게 가지만 지금은 loop memory의 최신화만 말한다. memory와 작업
환경은 둘 다 context보다 오래 살고, 둘 다 그 context에서만 바로잡을 수 있다 — 환경의 정리는 정비에 덧붙는 일이 아니라
정비가 빠뜨린 절반이다. 순서도 있다: 환경을 먼저 치워야 memory가 남은 것만 적는다. 자동 지시 뒤에 남는 폭이 실전에서
넉넉했다는 owner의 관측(2026-12)이 이 일을 지시에 실을 여유를 확인한다.

## What Changes

- 정비 지시(`format_prepare_notice`)가 두 가지를 차례로 말한다: 네 작업이 환경에 남긴 것 가운데 더는 필요 없는
  것을 먼저 치우고, 그다음 loop memory를 최신화한다. 문구는 도달할 상태만 담는다 — 치울 것의 종류도 방법도
  agent의 재량이다. 사람이 부르는 `/ploop:prepare-compact`와 자동 compaction 앞의 hook이 여전히 한 문구를 쓴다.
- 지시가 나가는 조건·횟수·경로는 그대로다. compaction을 붙들지 않는 것도 그대로다.
- skill의 description·notice, README·site의 한 줄, spec의 Purpose, 정본(결정 28·hook 표·한계·파일 map)이 이 형태와
  이유를 적는다.
- 같은 기준(문구는 도달할 상태만, 재언과 열거는 지운다)으로 rebalance brief(`format_rebalance_brief`)의 "Re-aim" 문단을
  줄인다: anchor에 대한 일반 서술("everything in this loop is judged against its text")은 뒤따르는 개정의 기준과 파급이
  각자 이미 말하므로 지우고, 개정이 다시 판정하는 것의 열거(끝난 일·진행 중인 일·위임한 일·memory)도 지운다 — brief가
  청하는 것이 그 추적이다. spec(`ploop-rebalance`)의 요구사항은 그대로다.
- 함께 실리는 owner 결정(2026-12-15): ploop advisor와 refine synod의 effort가 `max`에서 `high`가 된다. model은 그대로다.

## Capabilities

### New Capabilities

(없음)

### Modified Capabilities

- `ploop-compaction-prep`: 정비 지시가 loop memory의 최신화 앞에 작업 환경의 정리를 요구한다.

## Impact

- `plugins/ploop/src/prompt.py`, `plugins/ploop/skills/prepare-compact/SKILL.md`, `plugins/ploop/ARCHITECTURE.md`,
  `README.ko.md`·`README.md`, `site/index.html`·`site/ko/index.html`. hook의 기계(gauge·기준·marker)는 그대로다. ploop 0.73.0 → 0.74.0.
- `plugins/ploop/agents/advisor.md`, `plugins/refine/agents/synod.md`. refine 0.18.0 → 0.19.0.
