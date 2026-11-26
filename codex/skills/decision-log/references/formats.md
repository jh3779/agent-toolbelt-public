# 결정 기록 형식과 검사 항목

`scripts/decision_log.py`가 읽고 쓰는 형식이다. 이 형식은 실제 프로젝트의 기존 기록에서 가져왔고, 새 기록은 같은 모양으로 만든다.

## ADR — `docs/adr/NNNN-slug.md`

- 파일명: `NNNN-slug.md` (4자리 번호, 영문 소문자·숫자·-)
- 첫 줄: `# NNNN. 제목` (기존 변형 `# ADR-NNNN: 제목`도 읽는다)
- 상태 줄(앞 40줄 안): `- Status: Accepted (YYYY-MM-DD)`. `Proposed`, `Deprecated`, `Rejected`도 쓴다. 상태 뒤의 설명(`— …`)은 무시한다.
- 대체됨: `- Status: Superseded by NNNN` (날짜 없어도 된다)
- 대체함: 새 ADR 상단에 `- Supersedes: ADR-NNNN` (여러 개면 `ADR-0001, ADR-0002`)
- 본문(새로 만들 때의 틀): `## 맥락` / `## 결정` / `## 드라이버` / `## 검토한 대안` / `## 결과`. 자리표시는 `<…>` 한 줄

## DEC — `.agent/DECISIONS.md`

```markdown
## DEC-NNN: 제목
- **Decision**: …
- **Reason**: …
- **Alternatives**: …
- **Status**: Accepted      <!-- Proposed / Accepted / Deprecated / Rejected / Superseded by DEC-NNN -->
- **Date**: YYYY-MM-DD
- **Ref**: (선택) 이슈·PR·ADR 경로
- **Supersedes**: (선택, 대체함) DEC-NNN
```

- 번호는 3자리 이상(100을 넘으면 자동으로 늘어난다). 필드는 `- **이름**: 값` 한 줄 형식이다.
- 상태는 첫 단어로 읽는다(`Accepted (2026-10-03 사용자 결정)` → Accepted).

## 명령이 쓰는 줄

| 명령 | 바꾸는 것 |
|---|---|
| `new-adr` | 새 파일 `docs/adr/NNNN-slug.md` (기존 파일은 덮어쓰지 않음) |
| `new-dec` | `.agent/DECISIONS.md` 끝에 항목 추가 |
| `set-status` | 해당 기록의 상태 줄 하나 |
| `supersede` | 옛 기록의 상태 줄, 새 기록의 `Supersedes` 줄 |

쓰기는 임시 파일을 거쳐 한 번에 바꾼다. `--dry-run`은 diff만 보여 주고 쓰지 않는다.

## 검사 항목

**오류**(exit 1)

| 코드 | 뜻 |
|---|---|
| `ADR-NUM-DUP` / `DEC-NUM-DUP` | 같은 번호가 둘 이상 |
| `ADR-NO-HEADER` | 첫 줄이 제목 형식이 아님 |
| `ADR-FILE-HEADER` | 파일명 번호와 제목 번호가 다름 |
| `ADR-NO-STATUS` | `- Status:` 줄이 없음 |
| `DEC-HEADING` | `## DEC-…` 줄이 `## DEC-NNN: 제목` 형식이 아님 |
| `ADR-SUPERSEDED-TARGET` / `DEC-SUPERSEDED-TARGET` | `Superseded by X`인데 X가 없음 |
| `ADR-SUPERSEDES-TARGET` / `DEC-SUPERSEDES-TARGET` | `Supersedes X`인데 X가 없음 |
| `ADR-REF-PATH` / `DEC-REF-ADR-PATH` | 백틱으로 인용한 `docs/adr/NNNN-….md`가 실제로 없음 |

**경고**

| 코드 | 뜻 |
|---|---|
| `ADR-GAP` / `DEC-GAP` | 번호 빈틈(삭제·철회일 수 있음) |
| `ADR-STATUS-VOCAB` / `DEC-STATUS-VOCAB` | 알 수 없는 상태 첫 단어 |
| `ADR-NO-DATE` | `Accepted`인데 날짜 없음 |
| `ADR-SUPERSEDED-NOREF` | `Superseded`인데 어느 ADR이 대체했는지 없음 |
| `ADR-PLACEHOLDER` | `Accepted`인데 `<자리표시>` 줄이 남음 |
| `ADR-SUPERSEDES-REVERSE` / `DEC-SUPERSEDES-REVERSE` | 대체된 쪽은 표시했는데 대체한 쪽이 옛 번호를 전혀 언급하지 않음 |
| `ADR-SUPERSEDES-STATUS` / `DEC-SUPERSEDES-STATUS` | 대체한다고 했는데 옛 기록의 상태가 `Superseded by` 새 번호가 아님 |
| `ADR-REF-NUM` / `DEC-REF-ADR-NUM` | `ADR-NNNN`을 언급하지만 그 번호의 파일이 없음 |
| `DEC-FIELD` | Decision·Reason·Alternatives·Status·Date가 비어 있거나 없음(필드별로 모아서 보고) |
| `DEC-DATE-FORMAT` | Date에 `YYYY-MM-DD`가 없음 |
| `DEC-ORDER` | 파일 안 항목이 번호 오름차순이 아님 |
| `DUP-TITLE` | 제목이 같은 기록 |

같은 코드가 6번 이상 나오면 처음 5개만 보여 준다(`--all`로 전부).
