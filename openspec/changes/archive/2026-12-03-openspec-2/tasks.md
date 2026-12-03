# Tasks — openspec-2

## 1. spec

- [x] 1.1 긴 requirement 13개의 delta(REMOVED + ADDED 10, MODIFIED 3), `External CLI provisioning`의 Node 하한
- [x] 1.2 placeholder Purpose 5개

## 2. tx

- [x] 2.1 pin 2.3.0(`openspec.py`, seed workflow, 이 repo의 workflow), Node 하한 문구
- [x] 2.2 archive 충돌 guard와 그 test 삭제
- [x] 2.3 apply skill의 gate를 `instructions apply`의 `state`로, archive skill의 Purpose 문장
- [x] 2.4 README, MEMORY.md seam 계약, version 0.19.4 → 0.20.0

## 3. init

- [x] 3.1 Node 판정을 22.20 하한으로(major·minor), tests, root version 0.7.1 → 0.7.2

## 4. Verification

- [x] 4.1 2.3.0에서 archive 충돌 거부·`skip_specs`·`instructions apply`의 `state` 실측(scratch 사본)
- [x] 4.2 root·tx `pytest`, `ruff`, archive 뒤 `validate --all --strict` 15/15
