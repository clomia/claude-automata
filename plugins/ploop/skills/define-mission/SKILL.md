---
name: define-mission
description: Write a mission anchor for ploop — a bounded goal to complete
argument-hint: "[description]"
disable-model-invocation: false
---

사용자의 설명(없을 수 있다): $ARGUMENTS

ploop은 agent가 오랜 시간 자율적으로 작업하는 loop다.
anchor는 그 loop를 붙들어 매는 기준 파일로, context가 유실되어도 항상 원문 그대로 보존된다.

**Mission은 완료 조건이 명확한 목표다.**
agent는 목표에 필요한 요구사항을 모두 달성하면 스스로 loop를 끝낸다 — 끝을 판정하는 근거는 anchor뿐이다.

# Instructions

1. 사용자를 추궁해 생각과 의도를 최대한 수집하라 — 열린 질문으로 시작해 여러 번의 질의응답을 거쳐라.
   - [CRITICAL] 사용자의 주장을 사실로 수용하지 마라. **False assumption이 가장 위험하다.** 사용자의 말은 생각이나 의도로 해석하라.
2. 수집한 정보를 판단 기준으로 쓸 수 있는 축으로 종합하고, `ANCHOR.md`에 markdown 형식으로 mission을 작성하라.
3. 사용자가 anchor를 최종 검수하게 하라 — 내용을 모두 출력하지 말고 파일 확인을 요청하라.
4. 완료 후 이 directory에서 `claude --permission-mode bypassPermissions "/ploop:launch ANCHOR.md"`로 loop를 띄우라고 안내하라.
   - 고친 anchor는 그 session에서 같은 launch를 다시 치면 이어받는다.

# Mission 규칙

- [IMPORTANT] **Acceptable boundaries**와 **달성할 최종 상태**를 명확히 서술해야 한다.
- [IMPORTANT] Anchor는 SoT다. 장기간 loop에서도 변하지 않는 거시적인 관점으로 서술해야 한다.
  - 변할 수 있는 주장이나 디테일한 정보들은 별도 파일로 분리해 `# Reference`로 link해라.
  - Anchor는 체크리스트가 아니다. 체크리스트는 agent가 anchor로부터 도출해내는 것이다.
  - agent가 자신의 역할을 깊이 이해할 수 있도록 배경과 근거를 명확히 서술해라.
- harness(CLAUDE.md, rules 등)가 제공하는 내용은 중복이니 anchor에 넣지 마라.
- ROI(분량 대비 정보)가 높은 문서를 작성하라 — 중요한 단어만 남기고, 작성 후 더 irreducible하게 줄일 수 있는지 재검토하라.
- (선택) 마감이 실재하면 timezone까지 적는다. loop는 정지마다 지금 시각을 듣고 거기에 댄다. 마감 없는 mission에 만들어 붙이지 마라.
- 구조는 Background → Mission → Constraint → Reference 순이다. `# Mission`(달성할 최종 상태)과 `# Constraint`(허용 범위)는 필수, `# Background`(목표의 배경)와 `# Reference`(URL·파일 경로)는 선택이며, section은 자유롭게 추가할 수 있다.
