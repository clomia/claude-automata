# principles-plugin

## Why

판단의 원칙은 어떤 일에나 쓰인다. 지금은 repository마다 rule 파일로 사본을 두고, 사본은 갈라진다. 일의 대부분을 하는 고용된 agent에게도
닿아야 하고, compaction 뒤에도 서 있어야 한다.

## What Changes

- 새 plugin `principles`: 설계 원칙과, 그것을 코드가 없는 자리에서 말하는 글 한 장. session과 고용된 agent의 시작에 놓인다.
- marketplace는 그것을 꺼 둔 채로 싣고, `init`은 꺼 둔 plugin을 켜지 않는다.
- refine:code의 원칙은 그 설계 원칙의 사본이 된다. 이 repository의 rule 파일은 사라지고 plugin을 켠다.

## Capabilities

### New Capabilities

- `principles`: 원칙의 글이 누구 앞에 언제 놓이는가.

### Modified Capabilities

- `init-cli`: 켜는 plugin에서 marketplace가 꺼 둔 것이 빠진다.
