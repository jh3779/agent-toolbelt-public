---
name: traffic-control
description: >
  작업 방향 이탈 방지 스킬. 프로젝트의 `.agent/`(PROJECT_CONTEXT·HANDOFF)에서 목표·제약·권한을 기준선으로
  읽어, 사용자 요청이 그 기준선에서 벗어나는지 점검하고 이탈 시 진행 전에 확인한다. SessionStart 훅
  (traffic-control.py)이 설치돼 있으면 세션 시작 때 자동 주입되고, 이 스킬은 수동 점검·재주입에 쓴다.
  Triggers: "traffic-control", "트래픽 컨트롤", "방향 점검", "이탈 점검", "목표 벗어났는지", "기준선 확인",
  "지금 목표가 뭐였지", "scope check", "drift check".
---

# traffic-control — 방향 이탈 방지

## 하는 일

세 단계로 작동한다. 모든 단계에서 **읽기만 하고 파일을 수정하지 않는다.**

1. **기준선 로드** — `.agent/HANDOFF.md`의 Current Objective·Current Phase·Next Action·Open Issues,
   `.agent/PROJECT_CONTEXT.md`의 Constraints·Agent Permissions를 읽는다. 훅이 설치돼 있으면 세션 시작 때
   이미 주입돼 있으므로 다시 읽을 필요 없이 그 내용을 쓴다.
2. **정합성 대조** — HANDOFF의 서술을 실제 `git status`·`git branch --show-current`와 대조한다.
   어긋나면(예: 문서엔 미커밋 변경이 있다는데 git은 0개) 사실 그대로 보고한다.
3. **이탈 판정** — 현재 요청/진행 중 작업을 기준선과 비교해 아래 3분류로 알린다.
   - **정상** — Objective 범위 안, Constraints 위반 없음
   - **범위 확장** — Objective엔 없던 파일·기능 추가 → 진행 전 사용자 확인
   - **제약 위반 위험** — Constraints 금지/확인 필수 항목에 걸림 → 중단하고 확인

## 수동 점검 절차 (사용자가 호출했을 때)

1. `python3 "${CLAUDE_PLUGIN_ROOT}/hooks/traffic-control.py" <<< '{"cwd":"<프로젝트 경로>"}'` 로 기준선을 다시 뽑거나,
   `.agent/` 문서를 직접 읽는다 (Codex는 직접 읽기).
2. 위 3단계를 수행하고 결과를 근거(문서 섹션명·git 출력)와 함께 보고한다.
3. `.agent/`가 없으면 "기준선 없음 — handoff 스킬로 init 필요"라고만 알리고, 기준선을 추측으로 만들지 않는다.

## 하지 말 것

- 기준선(Constraints 등)을 추측으로 채우지 않는다. 문서에 없으면 없다고 말한다.
- 이탈을 발견해도 사용자 확인 없이 작업을 되돌리거나 중단 후 다른 방향으로 진행하지 않는다 — 알리고 묻는다.
- `.agent/` 문서를 이 스킬이 수정하지 않는다 (갱신은 handoff 스킬의 checkpoint 몫).
