# one-loop

## Why

ploop의 loop는 독립 agent(advisor)가 완수를 인증해야 끝났다. 그 독자를 위해 다른 agent(narrator)가 정지마다 기록을 남기고, 장부가 라운드와
이상을 셌다. 지금의 model은 anchor를 다시 읽고 상태를 대는 것만으로 일을 남기지 않는다. 감사는 정지마다 agent 둘의 값을 치르면서 그보다 더 주는
것이 없고, 이 감사가 있을 때만 뜻이 있는 선택(누가 끝내는가, 쉬어도 되는가)이 anchor를 쓰는 모두에게 놓였다.

## What Changes

- advisor와 narrator, 라운드와 장부, 감사 기록이 사라진다.
- loop는 한 종류다. 일이 남으면 정지를 되밀고, 기다림만 남고 깨울 것이 있으면 쉰다. `end:`와 `rest:`를 고르지 않는다.
- 끝은 main이 낸다: 깨울 것이 없는 hold가 loop를 끝내는 명령을 싣는다.
- `deadline:`을 재는 기계가 사라지고, hold가 지금 시각을 말한다.
- 있던 anchor는 그대로 launch된다. 사라진 key는 anchor의 말로 남는다.
- docent의 `--exclude-converged`가 사라진다.
- `principles`: 역할을 맡은 독자의 말이 어디까지 값이 있는지를 출처의 문장이 말하고, 만나는 쪽의 문장은 이야기 대신 아는 것을 적으라고 한다.

## Capabilities

### New Capabilities

- `ploop-loop`: 정지, 쉼, 끝.

### Modified Capabilities

- `ploop-completion-gate`·`ploop-deadline`·`ploop-own-end`·`ploop-own-rest`: 통째로 사라진다.
- `ploop-candidates`·`ploop-compaction-at-rest`·`ploop-compaction-prep`·`ploop-docent`·`ploop-memory`·`ploop-rebalance`·
  `ploop-wake-integrity`·`unattended-runs`: 감사와 종류를 가리키던 말이 빠진다.
