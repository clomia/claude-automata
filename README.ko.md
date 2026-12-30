<p align="center">
  <a href="https://claude-automata.clomia.com/"><img src="https://raw.githubusercontent.com/clomia/claude-automata/main/site/assets/banner.png" alt="claude-automata: 24/7 full self-driving for Claude Code" width="840"></a>
</p>

<p align="center"><strong>agent는 끝났다고 생각하는 순간 멈춥니다. claude-automata는 정말로 끝났을 때 멈춥니다.</strong></p>

<p align="center">
  인간 기억 구조를 본뜬 Claude Code agent 환경.<br>
  몇 달짜리 작업을 맡기고 쉬세요. 며칠에 걸쳐 완료합니다.
</p>

<p align="center"><a href="https://claude-automata.clomia.com/"><strong>자세히 보기</strong></a></p>

<p align="center"><sub>이 README는 요약입니다. 사이트가 전체 시스템을 애니메이션으로 안내합니다.</sub></p>

<p align="center">
  <a href="https://pypi.org/project/claude-automata/"><img src="https://img.shields.io/pypi/v/claude-automata?style=flat&color=f54e00" alt="PyPI"></a>
  <a href="https://github.com/clomia/claude-automata/blob/main/LICENSE"><img src="https://img.shields.io/pypi/l/claude-automata?style=flat&color=447e48" alt="License"></a>
</p>

[English](https://github.com/clomia/claude-automata/blob/main/README.md) | 한국어

---

Claude Code는 끝났다고 믿는 순간 turn을 끝내고, 다음 compaction에서 세부를 잊습니다. claude-automata는 Claude Code를 인간 기억이 작동하는 방식으로 재구성합니다:

| Plugin | 기억 역할 |
|---|---|
| **ploop** | 작업기억: 단일 세션이 당신이 박아 둔 목표에 매여 며칠에 걸쳐 자율 항해합니다 |
| **tx** | consolidation: 장기기억으로 가는 심사 관문(verify, CI, squash merge) |
| **refine** | 재접지: 기술 부채를 제거하는 대규모 워크플로우 |

장기기억은 database가 아니라 repository의 git 추적 text 그 자체입니다. 회상은 grep입니다. gate를 통과하지 못한 것은 의도적으로 loop와 함께 죽습니다.

청하기 전에는 꺼져 있는 것이 하나 더 있습니다: **principles**는 session과 session이 고용하는 모든 agent 앞에 판단의 원칙 한 장을 놓습니다.

## 시작하기

당신의 repository에서 Claude Code를 열고 다음 지시를 입력하세요:

```
curl -sSL 로 https://raw.githubusercontent.com/clomia/claude-automata/refs/heads/main/INSTALL.md 를 읽고 claude-automata를 설치하라.
```

agent가 [INSTALL.md](https://github.com/clomia/claude-automata/blob/main/INSTALL.md)를 읽고 claude-automata를 설치합니다. [Claude Code](https://claude.com/claude-code)와 [uv](https://docs.astral.sh/uv/getting-started/installation/), GitHub repository가 필요합니다. POSIX(macOS / Linux / WSL). 설치는 repository에 commit됩니다: 새 machine에서 clone해도 session을 열면 plugin이 스스로 갖춰집니다.

## 루프 운용 방법

```
/ploop:define-mission          # agent가 당신을 interview하여 의도를 해석하고 anchor를 작성합니다
claude --permission-mode bypassPermissions "/ploop:launch ANCHOR.md"   # 새 session이 열리고 loop가 출항합니다
```

agent가 끝났다고 말하면 hook이 정지를 막고 anchor로 돌려보냅니다.

```
agent › Mission accomplished. Stopping.
hook  › Stop blocked. Re-read your anchor and hold your state against it.
agent › The mobile layout was never measured. …resuming.
```

loop는 anchor가 요구하는 것이 하나도 남지 않았을 때 agent가 끝내고, 기다림만 남으면 쉬다가 무언가 도착하면 깨어납니다. [사이트에서 보세요.](https://claude-automata.clomia.com/#done) anchor는 모든 auto-compaction에서 살아남고, 구독 요금제 이용 약관을 완전히 준수합니다.

<details>
<summary><strong>일시정지 · 재개 · 관찰</strong></summary>

<br>

- Auto-Compact는 켜 두세요. loop는 무인으로 돕니다: session을 `claude --permission-mode bypassPermissions`로 여세요(그 밖에서는 launch가 거부됩니다). loop 안에서는 사람을 기다리는 일이 없습니다 — 물어볼 승인은 스스로 거절하고 나아갑니다.
- `/ploop:launch`는 anchor의 본문도, anchor가 사는 파일의 이름도 받습니다. 명령줄에서도 됩니다: `claude --permission-mode bypassPermissions "/ploop:launch anchor.md"`. 파일을 고치고 다시 launch하면 loop가 새 본문으로 이어 갑니다. 스크립트에서는: loop가 켜져 있는 동안 `~/.claude/plugins/data/ploop-claude-automata/<session id>_active`가 있습니다.
- `/ploop:off`는 루프 일시정지. `/ploop:on`은 루프 재개(복원)로, 실수로 누른 ESC·API error·session limit로 멈춘 loop도 깨웁니다 (turn이 돌고 있으면 ESC로 끊은 뒤).
- `/ploop:docent`는 루프의 진행 상황을 보고합니다. **동일한 디렉토리의 별도 session**에서 실행하세요: 질문은 docent에게 하고, loop session은 건드리지 않습니다.
- `/ploop:prepare-compact`는 직접 `/compact` 하기 전에 실행합니다: agent가 작업 환경에서 쓸모가 다한 것을 정리한 뒤 loop memory를 최신화합니다. 자동 compaction 앞에서는 loop가 같은 지시를 스스로 받습니다.
- `/ploop:rebalance`는 긴 loop의 중간 점검입니다: agent가 지나온 길·나아갈 길·전략을 기록에서 검토하고, 방향이 달라졌으면 anchor 자체를 개정합니다.

</details>

## 변경을 transaction으로

tx는 에이전트가 알아서 사용합니다. 모든 변경은 무결성 경계 뒤에서 검증과 CI를 통과한 하나의 squash merge로 안착하고, 그동안 tx가 base branch 쓰기를 차단합니다. 당신은 진행 중인 작업이 아니라 merge된 결과를 봅니다.

## Repository 정비

```
/refine:code [영역] · /refine:docs [영역]
```

기술 부채를 제거하는 레포지토리 전역 워크플로우입니다: 코드 architecture, 문서-코드 정합. 표현 계층만 만지며 behavior는 바꾸지 않습니다. codebase 전체를 훑느라 한 번에 10시간 이상 걸릴 수 있고, 진행은 `/workflows`에서 봅니다. loop처럼 무인으로 돌며 bypassPermissions session에서만 시작합니다.

---

<p align="center"><a href="https://claude-automata.clomia.com/"><strong>자세히 보기</strong></a></p>

Apache-2.0 · 재귀적 자기개선: claude-automata는 claude-automata에서 개발됩니다. 이 repository의 모든 기여는 이 환경을 돌리는 Claude Code agent가 작성했습니다.
