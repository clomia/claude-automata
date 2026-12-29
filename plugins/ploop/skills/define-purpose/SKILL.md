---
name: define-purpose
description: Write a purpose anchor for ploop — an ongoing direction to advance
argument-hint: "[description]"
disable-model-invocation: false
---

사용자의 설명(없을 수 있다): $ARGUMENTS

ploop은 agent가 오랜 시간 자율적으로 작업하는 loop다.
anchor는 그 loop를 붙들어 매는 기준 파일로, context가 유실되어도 항상 원문 그대로 보존된다.

**Purpose는 완료 조건 없이 방향만 가진다.**
agent는 Purpose로부터 **스스로 요구사항을 만들며 나아가야 한다.**
끝은 anchor가 말하거나 사용자가 낸다.

# Instructions

1. 사용자를 추궁해 생각과 의도를 최대한 수집하라 — 열린 질문으로 시작해 여러 번의 질의응답을 거쳐라.
   - [CRITICAL] 사용자의 주장을 사실로 수용하지 마라. **False assumption이 가장 위험하다.** 사용자의 말은 생각이나 의도로 해석하라.
2. 수집한 정보를 판단 기준으로 쓸 수 있는 축으로 종합하고, `ANCHOR.md`에 markdown 형식으로 purpose를 작성하라.
3. 사용자가 anchor를 최종 검수하게 하라 — 내용을 모두 출력하지 말고 파일 확인을 요청하라.
4. 완료 후 이 directory에서 `claude --permission-mode bypassPermissions "/ploop:launch ANCHOR.md"`로 loop를 띄우라고 안내하라.
   - 고친 anchor는 그 session에서 같은 launch를 다시 치면 이어받는다.

# Purpose 규칙

- [IMPORTANT] **Acceptable boundaries**와 **나아갈 방향**이 명확히 정의되어야 한다.
  - agent의 역할, **존재 이유**를 정의하라.
  - agent가 스스로 할 일을 찾고 판단할 수 있는 기준을 서술하라.
- [IMPORTANT] Anchor는 SoT다. 장기간 loop에서도 변하지 않는 거시적인 관점으로 서술해야 한다.
  - 변할 수 있는 주장이나 디테일한 정보들은 별도 파일로 분리해 `# Reference`로 link해라.
  - Anchor는 체크리스트가 아니다. 체크리스트는 agent가 anchor로부터 도출해내는 것이다.
  - agent가 자신의 역할을 깊이 이해할 수 있도록 배경과 근거를 명확히 서술해라.
- harness(CLAUDE.md, rules 등)가 제공하는 내용은 중복이니 anchor에 넣지 마라.
- ROI(분량 대비 정보)가 높은 문서를 작성하라 — 중요한 단어만 남기고, 작성 후 더 irreducible하게 줄일 수 있는지 재검토하라.
- 남은 일이 없으면 무엇에서 다음 요구사항을 도출하는지 anchor가 말하게 하라. 기다림만 남은 loop는 깨울 것(monitor·예약된 wakeup·inbox)이 있는 동안 쉰다.
- (선택) session보다 오래 살 purpose에는 anchor 최상단 frontmatter의 `memory: <경로>`로 loop의 기억이 놓일 markdown file을 정한다 — launch directory 기준이다. 새 session의 loop가 그것을 이어받고, compaction 뒤마다 본문이 다시 놓인다.
- (선택) 바깥의 일을 잃지 않고 받아야 하는 purpose에는 같은 자리에 `inbox: <directory>`를 정한다. 거기 놓인 file이 loop를 깨우고, 수정 시각이 앞날인 file은 그때 깨운다. 다른 깨울 것 없이도 쉴 수 있다.
- 구조는 Background → Purpose → Constraint → Reference 순이다. `# Purpose`(나아갈 방향)와 `# Constraint`(허용 범위)는 필수, `# Background`(방향의 배경)와 `# Reference`(URL·파일 경로)는 선택이며, section은 자유롭게 추가할 수 있다.
