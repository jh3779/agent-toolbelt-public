---
name: design-reference-capture
description: "Use when the user wants to save a visual design reference (look and feel: palette roles, type hierarchy, layout, components, motion, mood) from a screen recording, screenshot or website URL into the personal design-reference library, or to look something up in that library. Not for UX/UI working rules or component-choice guidance (see ui-component-choice, design-review), and not for analysing a live site for one specific project (see design-generation/reference-analysis). Triggers: 디자인 레퍼런스 저장, 레퍼런스 만들어줘, 이 릴스 디자인 정리, 디자인 라이브러리에 추가, 레퍼런스 찾아줘, 무드보드, design reference capture."
metadata:
  origin: self-built (2026-11-07). Dogfooded once on 2 iPhone screen recordings + 1 screenshot. Uses reel-to-skill's slicer and, for URLs, the Chrome extension. A Codex copy exists (codex/skills/design-reference-capture, bundles its own slicer copy).
---

# design-reference-capture — 디자인 레퍼런스를 만들어 라이브러리에 보관

**디자인(보이는 모습)에 대한 레퍼런스**를 만든다. "어떻게 일할지"(UX 규칙, 컴포넌트 선택 기준)가 아니라 "어떻게 보이는지"(팔레트의 역할, 타이포 위계, 레이아웃, 컴포넌트 모양, 모션, 무드)를 말로 기록해 두고 나중에 다시 찾아 쓰게 한다.

## 이 스킬의 자리

| 하고 싶은 일 | 쓸 스킬 |
|---|---|
| 본 디자인을 **라이브러리에 저장**·조회 | 이 스킬 |
| 특정 프로젝트를 위해 **URL을 실측 분석**하고 토큰 초안까지 | `design-generation/reference-analysis` |
| 스타일 방향이 아직 안 정해짐 | `design-interview` |
| UX 규칙·컴포넌트 선택(스피너/스켈레톤 등) | `design-review`, `ui-component-choice` |

URL이 입력이면 측정은 `reference-analysis`가 한다(같은 스크립트를 복제하지 않는다). 이 스킬은 그 결과를 **라이브러리 항목으로 옮겨 적는 일**을 맡는다.

## 가드레일 (반드시)

- **이미지는 저장하지 않는다.** 프레임·스크린샷·썸네일 모두 라이브러리에 넣지 않는다. 출처 메타(계정명, URL, 날짜, 화면에 보인 서비스·사이트 이름, 원본 파일명, 녹화 길이)만 남긴다.
- **값과 문구를 옮기지 않는다.** 색은 정확한 코드가 아니라 **역할과 관계**("어두운 남색 배경, 채도 높은 파란 강조 하나, 보조 글자는 회색")로, 문구는 옮기지 않고 위계·톤만 적는다. (`reference-analysis`의 "역할 구조만 가져온다" 원칙을 따르되, 그쪽 보고서가 참고값으로 남기는 측정값도 이 라이브러리에는 싣지 않는다. 값은 프로젝트 정체성에 맞게 나중에 새로 정한다.) 크기도 px 같은 절대값 대신 "카드 크기에 비해 큰 둥글기"처럼 상대적으로 적는다.
- **"배우려는 것"이 없으면 저장하지 않는다.** 이유 없는 레퍼런스는 버린다. 사용자에게 한 줄을 받는다.
- 인스타그램 등 URL 다운로드·쿠키 인증은 하지 않는다(`web-reach` Guardrail과 같음). 입력은 사용자가 가진 로컬 녹화·스크린샷이거나 공개 웹페이지 URL이다.
- 분석 대상 디자인이 로그인 뒤 서비스의 내부 화면, 결제 화면, 타인의 개인정보가 보이는 화면이면 분석·저장하지 않는다. 인스타그램 앱 화면은 입력 경로일 뿐 분석 대상이 아니다.
- 남의 영상·디자인이다. 항목에는 **내 말로 쓴 설명**만 둔다.

## 라이브러리 위치

- **소스 저장소의 `design-references/`** 에 쓴다: `$HOME/Developer/agent-toolbelt/design-references/` (`entries/`와 `INDEX.md`).
- **플러그인 설치본(`${CLAUDE_PLUGIN_ROOT}`, `~/.claude/plugins/cache/...`) 안에는 쓰지 않는다.** 업데이트 때 교체되어 사라진다.
- 폴더가 없으면 만들지 말고 사용자에게 소스 저장소 위치를 묻는다.
- 저장소는 비공개로 유지한다(README의 공개 금지 주의사항). 항목을 쓴 뒤 **커밋·푸시는 사용자가 요청할 때만** 한다.

## 흐름 A — 녹화·스크린샷 입력

1. **입력 확인**: 파일 경로, 이 디자인이 무엇인지(앱/웹/포스터/인포그래픽), **"배우려는 것"** 한 줄, 가능하면 스타일 키워드. 릴스 설명문은 따로 받지 않는다(2026-11-07 결정). 녹화에서 잘린 캡션은 한계로 둔다.
2. **슬라이스**(녹화만; 스크린샷은 건너뛰고 이미지 한 장 = 구간 한 개):
   ```bash
   python3 ${CLAUDE_PLUGIN_ROOT}/skills/reel-to-skill/scripts/slice_video.py "<녹화파일>" --out <작업폴더> --max-slice 4
   ```
   `4`는 구간 길이의 상한이고 구간마다 프레임이 2장 나오므로 프레임 간격은 그 절반쯤이다. 정적인 룩을 읽는 데는 충분하다. **모션이 핵심 학습 대상이면** `--max-slice 2`까지 줄이되, 그래도 프레임 간격이 약 1초라 움직임은 추정이라고 항목에 적는다. ffmpeg와 ffprobe가 필요하다(슬라이서의 요건). 작업 폴더는 저장소 밖(임시 폴더)에 둔다.
3. **분석가 1개**(입력이 작으면 에이전트 하나로 충분. 구간이 많을 때만 나눈다)가 프레임을 직접 읽고 아래 구조로 정리한다. 프롬프트에 반드시 넣을 규칙:
   - 화면에 **보이는 것만** 적는다. 추측하지 말고, 작거나 잘려서 못 읽은 것은 `unreadable`에 적는다.
   - **서비스 자체 UI**(인스타그램의 좋아요·진행 막대·하단 메뉴 등)는 분석 대상이 아니다.
   - 색은 정확한 코드를 만들어 내지 말고 역할과 관계, 대략적인 색 계열로 적는다. 프레임 압축·조명 때문에 색이 달라 보일 수 있음을 감안해 `(프레임 추정)`을 붙인다.
   - 문구는 옮기지 않고 위계·톤만 적는다.
   - 출력: `mood`(무드 키워드), `palette`(배경·표면·글자·보조·강조의 역할), `typography`(서체 인상·위계 단계·굵기 대비·언어), `layout`(격자, 밀도, 여백, 정렬, 구성 순서), `components`(모서리·그림자·테두리·버튼·카드 인상), `motion`(보이는 움직임이 있을 때만), `imagery`(사진·일러스트·아이콘 성격 — 항목의 "컴포넌트 모양" 절에 적는다), `distinctive`(이 디자인을 이 디자인답게 하는 것 2~3개), `unreadable`.
4. **핵심 주장은 원본 프레임을 직접 열어 확인한다.** 분석가가 환경(촬영된 노트북의 브라우저 등)이나 보여진 페이지 내용을 디자인으로 오인하는 일이 있었다(reel-to-skill 첫 실행의 교훈).
5. 항목 초안을 만들어 사용자에게 **제목·태그·배우려는 것**을 확인받는다.

## 흐름 B — URL 입력

1. `design-generation/reference-analysis/SKILL.md`를 열어 그 절차대로 실측한다(브라우저 도구가 없으면 그 스킬의 저하 모드).
2. 산출된 분석 리포트를 읽고 라이브러리 항목 형식으로 옮겨 적는다. 값(정확한 색 코드·픽셀 크기 목록)은 가져오지 않고 역할 구조와 위계 단계 수, 상태 표현 방식만 옮긴다. `측정 방식`은 실측했으면 "브라우저 실측", 저하 모드(스크린샷만 분석)였으면 "스크린샷 추정"으로 적고, 후자는 `한계`에 실측이 아님을 한 줄 쓴다.
3. 이후는 아래 "저장"과 같다.

## 저장

1. **중복 확인**: `design-references/INDEX.md`와 `entries/`를 제목·태그·출처 계정으로 검색해 같은 대상이 있으면 새로 만들지 말고 기존 항목을 갱신할지 묻는다.
2. `references/entry-template.md` 형식으로 `design-references/entries/<YYYY-MM-DD>-<slug>.md`를 쓴다.
3. `INDEX.md`에서 `medium`에 맞는 섹션(웹 / 앱 / 기타)의 표에 한 줄을 추가한다(최신이 위). 파일은 만들었지만 **커밋하지 않았다**고 사용자에게 알린다.
4. 항목에는 **측정 방식**(브라우저 실측 / 녹화 프레임 추정 / 스크린샷 추정)과 한계를 반드시 적는다. 프레임 추정은 정확도가 낮다.

## 조회

사용자가 "○○ 느낌의 레퍼런스 있어?"라고 하면 `INDEX.md`의 제목·태그·배우려는 것을 검색해 후보를 보여 준다. 항목 내용을 그대로 읊지 말고 **차용/변형/폐기 판단**과 함께 정리해 준다. 새 프로젝트의 디자인 결정으로 이어질 때는 `design-system-docs`로 넘긴다.

## 한계

- 녹화·스크린샷에서 얻는 색·크기는 추정이다. 정확한 값이 필요하면 URL을 `reference-analysis`로 실측한다.
- 이미지를 저장하지 않으므로 나중에 눈으로 비교할 수는 없다. 말로 쓴 기록과 출처 메타를 단서로 원본을 다시 찾아야 한다.
- 슬라이서는 장면 감지가 거의 되지 않는 영상에서 시간 간격으로만 나눈다(reel-to-skill의 알려진 한계).
