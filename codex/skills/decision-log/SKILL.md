---
name: decision-log
description: "Use when recording, superseding or auditing project decision records: ADRs (docs/adr/NNNN-slug.md) and the lightweight DEC log (.agent/DECISIONS.md). A bundled script numbers new records, sets status, marks supersession in both directions and checks integrity (duplicate numbers, broken supersede links, missing fields, dangling ADR paths) in the project's existing formats; the agent writes only the prose. Advisory: no hooks, never blocks a write, never commits. Triggers: 결정 기록, ADR 써줘, ADR 만들어줘, 결정 대체, supersede, DEC 추가, 결정 로그 점검, 결정 정합성, decision log check."
metadata:
  origin: Claude 판(skills/decision-log)에서 2026-11-07 이식 — 경로만 Codex용($SKILL_DIR)으로 개작, 본문 동일. Codex에서 실행해 본 적 없음. 원래 출처: inspired by the living-docs idea of CLI-owned numbering/lifecycle/validation. Own implementation, no code from it. Tested on synthetic projects and read-only on five real projects.
  status: v1 - advisory only (no hooks), two formats only (ADR + DEC).
---

> **`$SKILL_DIR`** = 이 `SKILL.md`가 들어 있는 폴더의 절대경로(플러그인 설치본 안). 모르면 `find ~/.codex -path '*/decision-log/SKILL.md'`로 찾아 그 상위 폴더를 쓴다.

# decision-log — 결정 기록의 번호·상태·대체·점검

결정 기록은 쓰는 것보다 **유지하는 것**이 어렵다. 번호가 겹치고, 대체한 결정이 "현재"처럼 남고, 인용한 ADR 경로가 깨진다. 이 스킬은 그 **기계적인 부분**(번호 매기기, 상태 줄, 양방향 대체 표시, 정합성 검사)을 스크립트에 맡기고, **판단이 필요한 글**(맥락·이유·대안)만 에이전트가 쓰게 한다.

- 기존 형식을 읽고 맞춘다: ADR은 `docs/adr/NNNN-slug.md`, DEC는 `.agent/DECISIONS.md`(`handoff` 스킬이 만드는 파일). 기존 문서를 고쳐 쓰지 않아도 된다.
- **조언만 한다.** 훅이 없고, 쓰기를 막지 않고, 커밋·푸시를 하지 않는다.

## 어디에 쓰나 — 두 계층

| 기록 | 위치 | 언제 |
|---|---|---|
| **ADR** | `docs/adr/NNNN-slug.md` | 되돌리기 어려운 결정: 아키텍처·저장소·API·보안 정책·큰 범위 변경. 맥락·대안·결과를 갖춘 정식 문서 |
| **DEC** | `.agent/DECISIONS.md` | 작업 흐름 안의 가벼운 결정과 교훈. 한 항목에 Decision·Reason·Alternatives·Status·Date |

- **한 사실은 한 곳에만 둔다.** ADR로 있는 결정을 DEC에 다시 쓰지 않는다(DEC의 `Ref`로 가리킨다). 같은 근본 이유의 결정이 이미 있으면 새 기록을 만들지 말고 기존 항목에 보태거나 **대체**한다.
- 사소한 구현 디테일이나 일상적인 수정은 기록하지 않는다.

## 원칙

1. **번호는 도구가 매긴다.** 손으로 번호를 정하지 않는다.
2. **대체하지, 덮어쓰지 않는다.** 결정이 바뀌면 옛 기록을 `Superseded by …`로 남기고 새 기록을 쓴다. 옛 기록의 본문은 고치지 않는다.
3. **대체는 양쪽에 적는다.** 옛 기록은 `Superseded by`, 새 기록은 `Supersedes`.
4. **구조를 바꾸는 변경은 그 결정 기록과 함께 간다.** 새 모듈, 저장소 변경, 데이터 흐름 변경이면 같은 변경에 ADR/DEC가 있어야 한다.
5. **근거 없는 내용을 쓰지 않는다.** 모르는 맥락·날짜·대안은 지어내지 말고 `TODO(확인 필요): …`로 남긴다.

## 절차

스크립트는 `python3 $SKILL_DIR/scripts/decision_log.py <명령> [--root 프로젝트루트]`로 부른다(기본 루트는 현재 폴더, `--adr-dir docs/adr`, `--dec-file .agent/DECISIONS.md`로 위치를 바꿀 수 있다).

### 1. 먼저 현재 상태와 중복을 본다

```bash
python3 $SKILL_DIR/scripts/decision_log.py check
```

그리고 기존 제목을 훑어 같은 결정이 이미 있는지 본다. 있으면 새로 만들지 말고 보태거나 대체한다.

### 2. 만든다

```bash
# ADR — 한글 제목이면 --slug(영문 소문자·숫자·-)가 필요하다. 기본 상태 Proposed
python3 …/decision_log.py new-adr "Use SQLite for local storage" [--slug local-sqlite] [--status Accepted --date 2026-11-07]

# DEC — 기본 상태 Accepted. 결정 파일이 없으면 handoff init을 먼저(또는 --create로 최소 파일)
python3 …/decision_log.py new-dec "의존 경계 가드는 allowlist로" [--date 2026-11-07]
```

만든 뒤 **본문을 채운다**: ADR은 `<자리표시>` 줄(맥락·결정·드라이버·검토한 대안·결과)을, DEC는 빈 `Decision/Reason/Alternatives`를. 근거 문서·코드·대화에서 확인되는 내용만 쓴다. "그냥 이걸 골랐다"는 이유가 아니다. 채우지 않은 채 `Accepted`로 두면 `check`가 경고한다.

### 3. 상태와 대체

```bash
python3 …/decision_log.py set-status adr 3 Accepted        # Proposed / Accepted / Deprecated / Rejected
python3 …/decision_log.py supersede adr 1 5                # ADR 0001을 0005가 대체
python3 …/decision_log.py supersede dec 12 31              # DEC-012를 DEC-031이 대체
```

`supersede`는 옛 기록의 상태 줄을 `Superseded by …`로 바꾸고 새 기록에 `Supersedes` 줄을 넣는다. 이미 대체된 기록은 거부한다. 바뀔 내용을 먼저 보려면 모든 쓰기 명령에 `--dry-run`을 붙인다.

### 4. 점검한다

```bash
python3 …/decision_log.py check [--json] [--all]
```

- **오류**(exit 1)는 고친다: 번호 중복, 파일명과 제목 번호 불일치, Status 줄 없음, 없는 기록을 가리키는 대체·인용 경로.
- **경고**는 사용자에게 알리고 판단받는다: 번호 빈틈, 날짜 없는 Accepted, 채우지 않은 자리표시, 양방향 대체 표기 없음, 비어 있는 DEC 필드. 오래된 기록의 경고를 한꺼번에 고치려 들지 않는다.
- 항목 전체 목록과 심각도는 [references/formats.md](references/formats.md).

### 5. 하지 않는 것

- 커밋·푸시. 사용자가 요청할 때만 한다.
- 기존 기록의 본문을 몰래 고치는 것. 바꿀 일이면 대체한다.
- 번호를 손으로 정하거나 파일을 직접 만들어 번호를 건너뛰는 것.
- 점검 경고를 이유로 사용자 승인 없이 대량 수정하는 것.

## 다른 스킬과의 관계

- `handoff`: `.agent/DECISIONS.md`를 만들고 체크포인트에서 갱신한다. 새 DEC 번호는 이 스킬의 `new-dec`로 매기고 본문만 채우면 된다.
- `doc-drift-check`: 문서 안의 `file:line` 인용이 코드와 맞는지 검사한다. 이 스킬은 **결정 기록끼리의 정합성**(번호·대체·ADR 경로)을 본다. 둘 다 돌리는 것이 좋다.

## 한계

- 형식을 가정한다: ADR 첫 줄 `# NNNN. 제목`(또는 `# ADR-NNNN: 제목`), `- Status:` 줄(앞 40줄 안), DEC 제목 `## DEC-NNN: 제목`과 `- **필드**:` 줄. 다른 형식의 기록은 읽지 못해 "검사 대상 없음"이 될 수 있다.
- 검사는 **형태와 연결**만 본다. 결정의 내용이 맞는지, 최신인지는 보장하지 않는다.
- 상태값은 첫 단어(`Accepted`, `Superseded by …` 등)로 읽고 뒤의 설명은 무시한다.
- 실제 프로젝트 5개(ADR 23개, DEC 5~91개)에 읽기 전용으로 돌렸을 때 오류는 없었고 경고만 나왔다. 새 프로젝트의 형식이 다르면 경고가 많을 수 있다.
- 훅으로 강제하지 않으므로, 이 스킬을 부르지 않으면 규칙은 지켜지지 않는다.
