# anchored-memory — design

## Context

See proposal.md — Why; 요구는 specs. harness는 hook의 `additionalContext`를 10,000자에서 자르고(넘으면 경로와 앞 2,000자만 남긴다), 그
한도를 hook마다 따로 센다(공식 hooks 문서). 재정박은 이미 anchor 원문으로 그 한도를 쓴다.

## Goals / Non-Goals

**Goals:** 주소는 하나다. 기억은 main이 청하지 않아도 앞에 놓인다. 이름 짓지 않은 loop는 출력이 byte 그대로다.

**Non-Goals:** 기억의 형식과 내용 — main의 것이다. 이름 지은 곳을 만들거나 고치기 — 기계는 읽기만 한다. 사용자의 말을 따로 적기.

## Decisions

1. **선언은 frontmatter key다.** `end:`·`rest:`처럼 anchor의 사실이고, 모르는 구버전은 지나친다. 빈 값은 launch를 막는다: 읽지 못하는
   선언이 다른 loop를 arm하지 않는다.
2. **file과 directory를 하나의 key로 받고, 본문은 file에만 있다.** directory 안의 정해진 이름(색인 file)을 두는 길은 기각했다 — 규약이
   하나 늘고, 가리키고 싶은 file을 바로 이름 지으면 된다.
3. **본문은 다른 hook이 나른다.** 한 hook에 실으면 긴 anchor와 긴 기억이 서로를 밀어낸다. launch에서는 anchor가 skill 본문으로 가므로
   같은 배달의 남은 자리에 싣는다.
4. **잘리면 잘렸다고 말한다.** harness의 미리보기로 넘기면 앞 2,000자만 남는다.
5. **subagent는 ploop의 directory를 듣는다.** 정비 지시는 subagent에게도 간다(결정 28). 여러 worker가 main 앞에 놓이는 한 장을 고치면
   그 글의 주인이 사라진다.
6. **queue는 옮기지 않는다.** 기계가 읽는 file은 기계의 자리에 둔다. 이름 지은 곳이 file이면 queue가 들어갈 자리도 없다.
7. **launch는 queue를 비우지 않는다.** 비우던 까닭은 새 anchor가 빈 대기열로 시작하는 것이었는데, 승격 아니면 폐기는 main의 일이고 기계가
   대신한 폐기는 보이지 않았다. 남은 항목은 새 loop의 감사에서도 승격되지 않은 것으로 보인다 — 사실 그대로다.

## Risks / Trade-offs

- [긴 기억은 잘린다] → 어디를 읽을지 말한다. 앞에 놓일 만큼 짧게 두는 것은 main의 규율이다.
- [이름 지은 곳이 repository 안의 추적 file이면 tx의 gate가 쓰기를 막을 수 있다] → anchor의 작성자가 정한다.

## Migration Plan

도는 loop는 `/ploop:off` 뒤 `memory:`를 단 anchor를 다시 launch한다. 산문으로 다른 자리를 말하던 문장은 걷는다.
