# Tasks — marketplace-says

## 1. marketplace와 init

- [x] 1.1 manifest의 `renames`, 그것을 묶는 test(`plugins`에서 사라진 이름은 `renames`에 있다)
- [x] 1.2 init의 회수 제거: `RETIRED`·`retire`·settings key 제거·`retired` 줄, tests
- [x] 1.3 root version 0.12.0 → 0.13.0

## 2. ploop

- [x] 2.1 narrator `omitClaudeMd: true`, 결정 12
- [x] 2.2 version 0.70.0 → 0.71.0

## 3. 문서

- [x] 3.1 `INSTALL.md`, `ARCHITECTURE.md`(root·ploop), narrator 조사 기록의 재측정

## 4. Verification

- [x] 4.1 격리된 config의 실제 CLI: `renames`의 `null` 뒤 옛 key가 user·project settings에서 사라지고 옛
      설치본이 오류 없이 꺼지며, dependent의 update가 새 dependency를 들인다
- [x] 4.2 실제 loop(2.1.335, 최종 tree): narrator가 `omitClaudeMd`와 함께 돌고 loop가 advisor의 판정으로 끝난다
- [x] 4.3 `claude plugin validate`(marketplace, ploop), 다섯 project의 `pytest`·`ruff`, `openspec validate --strict`
