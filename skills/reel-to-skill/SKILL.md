---
name: reel-to-skill
description: "Use when the user has a screen recording (.mov/.mp4) of a reel or short tutorial video and wants to find out which tools, skills or techniques it shows, check whether they already exist (own toolbelt, GitHub, skill registries, web), and draft a new SKILL.md only for what is missing. Triggers: 릴스 녹화 분석, 영상에서 스킬 뽑기, 영상 슬라이스, reel to skill."
metadata:
  origin: self-built (2026-11-07). Step 1 (slice_video.py) is implemented and unit-tested. Steps 2-5 are agent instructions that were run once end to end on 2 iPhone recordings + 1 screenshot (2026-11-07). Transcription is deliberately not part of this skill. The lessons from that run are in "첫 실행에서 얻은 교훈".
---

# reel-to-skill — 녹화 영상 → 슬라이스 분석 → 시중 조사 → (없으면) 스킬 초안

## 입력과 가드레일

- 입력은 **사용자가 가진 로컬 녹화 파일**뿐이다. 인스타그램 등 URL 다운로드·쿠키 인증은 하지 않는다(`web-reach`와 같은 원칙 — 거기 Guardrail 참고).
- 원본 영상은 스킬 폴더·커밋에 넣지 않는다. 작업 폴더(`reel-work/`)는 로컬 전용이다(.gitignore).
- 남의 영상이다. `references/`에는 **구간 타임스탬프 + 내 말로 요약한 메모**만 남기고, 자막·대사 원문을 통째로 옮기지 않는다.
- 음성 자막 변환은 하지 않는다. 분석 대상은 화면(프레임, 화면에 박힌 자막 포함)뿐이다.

## 구조: 스크립트는 결정적인 부분, 에이전트는 판단이 필요한 부분

| 단계 | 담당 | 상태 |
|---|---|---|
| 1. 슬라이스·프레임 추출 | `scripts/slice_video.py` (ffmpeg만 사용) | 구현·테스트됨, 실제 녹화 2개로 실행 |
| 2. 구간 분석 → 후보 목록 | 서브에이전트(분석가) | 지침, 1회 실행 |
| 3. 시중 조사 → 판정 | 후보당 서브에이전트(조사가), 병렬 | 지침, 1회 실행 |
| 4. 반증 검증 | 별도 서브에이전트(검증가) | 지침, 미실행(첫 실행에 "없음" 판정이 없어 불필요했음) |
| 5. 초안 생성 | 메인 에이전트, 사용자 승인 후 | 지침, 1회 실행(초안 1건 생성) |

메인 에이전트는 조율만 하고 각 단계 산출물(JSON)을 작업 폴더에 남긴다. 서브에이전트에게는 필요한 파일 경로와 출력 형식을 프롬프트에 직접 적어 준다(대화 맥락을 공유하지 않는다).

## 1단계 — 슬라이스

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/skills/reel-to-skill/scripts/slice_video.py "<녹화파일>" [--out DIR] [--threshold 0.3] [--max-slice 2.5]
```

- 결과: `<out>/slices.json` + `<out>/frames/sNNN_a.jpg`(구간 시작 직후), `sNNN_b.jpg`(구간 중간).
- 컷이 거의 없는 영상은 `--max-slice` 초(기본 2.5초) 단위로 균등 분할된다. 슬라이스가 상한(80)을 넘으면 중단하므로 `--threshold`나 `--max-slice`를 올려 다시 실행한다.
- 실행 후 슬라이스 수와 길이를 사용자에게 한 줄로 보고하고, 너무 많거나 적으면 파라미터를 조정한다. 슬라이스가 늘면 2단계 분석 비용도 는다.
- 음성 자막 단계는 만들지 않기로 했다. `slices.json`에 `transcript` 필드는 없다.
- **촘촘한 간격 적용(2026-11-07)**: 기본 상한을 6초에서 2.5초로 낮췄다. 실제 녹화 12초 영상은 3개에서 5개로, 17초 영상은 3개에서 7개로 나뉜다. 12초 영상의 대표 프레임을 확인해 보니 위젯이 놓인 배치가 구간마다 달라지고, 드래그 중인 장면(드롭 슬롯 표시)도 별도 구간으로 잡혔다.
- **알려진 한계**: 실제 릴스 녹화 2개에서 `scene > 0.3` 컷은 여전히 0개다(커서·캡션·카메라 이동처럼 화면 일부만 바뀜). 경계는 시간 간격일 뿐 내용의 전환점이 아니다. 인스타그램 UI 영역(상태 표시줄·우측 버튼·하단 메뉴) 크롭과 설명 텍스트 입력은 **하지 않기로 했다**(2026-11-07 결정). 그래서 서비스 UI가 프레임에 그대로 남고 잘린 캡션은 복구하지 못한다. 분석가에게 서비스 UI는 무시하라고 지시하는 것으로 갈음한다.

## 2단계 — 구간 분석

- 입력이 작으면(슬라이스 약 8개 이하, 이미지 몇 장) **분석가 1개로 충분하다.** 첫 실행에서 프레임 12장과 이미지 1장을 에이전트 3개로 나눴더니 에이전트당 서브에이전트 토큰이 약 7.3만~8.3만이었다. 슬라이스가 많을 때만 약 8개씩 묶어 병렬(동시 최대 4개)로 나눈다.
- 분석가는 담당 프레임 이미지를 직접 읽고 인스타그램 자체 UI는 무시한다. **보이지 않는 것을 추측하지 말고**, 잘렸거나 작아서 못 읽은 것은 `unreadable`에 적게 한다.
- 출력(`analysis_*.json`): 구간마다 `{slice_id, shown:[{name, kind: tool|skill|technique|concept, evidence, confidence}], unreadable}`. `evidence`는 화면 문구의 짧은 인용(12단어 이하) 또는 한 줄 설명.
- **"독립 스킬로 만들 만한 것만"** 기준을 프롬프트에 넣는다. 안 그러면 일반 웹 관행(CSS 변수, `aria-label`, 인라인 SVG 등)까지 구간당 15개씩 쏟아낸다. 그런 항목은 상위 후보의 `includes`로만 보존한다.
- **병합은 필수**다. 메인이 `candidates.json`을 만든다: `{id, name, kind, sources, confidence, includes, verified, research_priority}`와 `dropped`(제외 항목과 이유). 후보는 한 번에 최대 8개까지만 조사한다.
- **핵심 주장은 원본 프레임을 직접 열어 확인한다.** 첫 실행에서 제품명이 화면에 나온 것(예: 브라우저 이름, 로고)이 사실은 촬영된 노트북의 환경이거나 보여진 웹페이지 내용이어서 제작 도구가 아니었다. 후보에 올리기 전에 이런 오인을 거른다.
- **녹화 특성**: 릴스는 반복 재생되므로 슬라이스 순서가 서사 순서가 아닐 수 있다(녹화가 중간에서 시작해 되돌아감, 마지막 프레임이 첫 프레임과 동일). 순서가 중요하면 진행 막대로 판단하고, 동일 프레임은 병합한다.
- **캡션 잘림**: 설명문이 "…"로 잘려 도구 이름이 빠지는 경우가 많다. 설명 텍스트를 따로 받는 입력은 두지 않기로 했으므로(2026-11-07 결정), 잘린 부분은 한계로 받아들이고 분석가의 `unreadable`에 기록한다.

## 3단계 — 시중 조사 (후보마다 서브에이전트 1개, 병렬)

조사 순서:
1. 내 toolbelt: `skills/*/SKILL.md`의 name·description 검색과 본문 grep. 있으면 `file:line`까지 적게 한다.
2. GitHub·레지스트리: `gh skill search`(미리보기 단계라 없을 수 있음), `gh search repos --topic=agent-skills`, skills.sh.
3. 웹 검색.

판정:
- **스킬 판정**(`skill_verdict`)과 **도구·레퍼런스 판정**(`tool_verdict`/`reference_verdict`)을 따로 낸다. 각각 `exists` / `partial` / `missing`. 합쳐서 하나로 내면 "라이브러리는 있고 스킬만 부분"인 경우가 가려진다.
- 모든 판정에 **근거 링크와 조회 날짜**를 붙인다. 링크 없이 `exists`를 주장하면 무효다. 스타 수·최종 푸시일은 `gh api repos/OWNER/REPO`로만 얻는다.
- **후보의 해석이 틀렸다고 말할 권한**을 조사가에게 준다. 첫 실행에서 "남의 사이트를 훑는 도구"로 적었던 후보가 조사 결과 "자기 페이지가 층별로 그려지는 연출"로 정정됐다. 이름을 알 수 없으면 `unidentified`로 두고 추측하지 않는다.
- `gh search`가 요청 한도에 걸릴 수 있다. 그 경우 `caveats`에 "조사가 얇았음"을 적게 한다(첫 실행에서 두 건이 그랬다). 판정은 "없음이 증명됨"이 아니라 "현재 증거 기준"이다.
- 비용: 조사가 한 곳당 서브에이전트 토큰이 약 9.5만~11만이었다. 후보 4개에 합계 약 40만이므로 상한 8개를 지킨다.

## 4단계 — 반증 검증

`missing` 판정 전체를 **다른 서브에이전트**가 다른 검색어로 다시 찾아본다. "있다"는 증거를 찾는 것이 임무다. 못 찾으면 `missing` 확정, 찾으면 `partial`/`exists`로 정정. (중복 스킬 제작이 비용이 크므로 `missing`만 반증한다.)

## 5단계 — 초안 생성 (사용자 승인 필수)

1. 확정된 `missing`/`partial` 목록을 사용자에게 보여 주고 어떤 걸 만들지 확인받는다.
2. 승인된 것만 `reel-work/<이름>/drafts/<skill-name>/SKILL.md` + `references/`에 만든다. **toolbelt의 `skills/`에 바로 쓰지 않는다.**
3. **벤더 원본 폴더는 건드리지 않는다.** `design-review`처럼 외부 패키지를 그대로 들여온 스킬의 `reference/`는 "원본 불변" 관례가 있으므로, 거기에 문서를 추가하지 말고 독립 스킬로 만든다.
4. **승인 전에 사실 대조를 한다.** 지식 성격의 스킬(규칙·기준을 말하는 것)은 공식 문서와 대조한 뒤 설치한다. 첫 실행에서 49개 주장 중 1건이 반박됐고 19건이 부분 지지였다. m3.material.io처럼 본문이 로드되지 않는 사이트는 Android·GitHub 문서로, Apple HIG는 JSON 엔드포인트로 읽는다. 확인하지 못한 항목은 "근거 수준" 표에 그대로 적는다.
5. 규격 검증: `skills-ref validate`가 있으면 사용하고, 없으면 frontmatter(`name`=폴더명, `description` 비어 있지 않음)를 수동 확인한다.
6. 사용자가 검토·승인한 뒤에만 `skills/`로 옮기고 커밋한다. Codex 사본(`codex/skills/`)은 별도 사본이라 따로 만들고 README의 스킬 개수를 갱신한다.

## 첫 실행에서 얻은 교훈 (2026-11-07)

- 입력: iPhone 화면 녹화 2개(12초, 17초)와 스크린샷 1장. 후보 4개 중 새로 만들 만한 것은 1건뿐이었고, 나머지는 이미 도구나 스킬이 있었다.
- 파이프라인에서 가장 가치가 컸던 곳은 3단계(시중 조사)였다. 분석 단계의 오해를 바로잡고, 만들지 말아야 할 것을 걸러냈다.
- 가장 약한 곳은 1단계 슬라이싱과 입력 정보 부족(잘린 캡션)이다. 슬라이스를 늘려도 영상 내용이 얇으면 한계가 있다.
