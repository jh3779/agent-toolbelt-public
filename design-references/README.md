# design-references — 개인 디자인 레퍼런스 라이브러리

`design-reference-capture` 스킬이 채우는 라이브러리다. **보이는 디자인**(팔레트의 역할, 타이포 위계, 레이아웃, 컴포넌트 모양, 모션, 무드)을 말로 기록한다. UX 규칙이나 컴포넌트 선택 기준은 여기에 두지 않는다(`ui-component-choice`, `design-review`).

## 규칙

- **이미지는 저장하지 않는다.** 프레임, 스크린샷, 썸네일 모두 넣지 않는다. 출처 메타(계정명, URL, 날짜, 화면에 보인 서비스·사이트 이름, 원본 파일명, 녹화 길이)만 남긴다.
- **값과 문구를 옮기지 않는다.** 색은 정확한 코드가 아니라 역할과 관계로, 문구는 위계·톤만 적는다.
- **"배우려는 것"(`learn_goal`)이 없는 항목은 만들지 않는다.**
- 항목에는 출처 메타(URL·계정명)가 들어갈 수 있다. 공개 저장소에 올리기 전에 남의 콘텐츠를 옮겨 적지 않았는지 확인한다.
- 항목은 스킬이 쓰고, 커밋은 사용자가 요청할 때만 한다.

## 구조

| 경로 | 내용 |
|---|---|
| `INDEX.md` | 목록 표. **웹 / 앱 / 기타 세 섹션**으로 나뉜다(최신이 위). 새 항목은 `medium` 값에 맞는 섹션에 한 줄 추가 |
| `entries/` | 항목 파일. `<YYYY-MM-DD>-<slug>.md` |
| 항목 형식 | `skills/design-reference-capture/references/entry-template.md` |

## 웹 / 앱 구분

- 구분 기준은 항목 frontmatter의 `medium`이다. 파일은 모두 `entries/`에 두고, 구분은 `INDEX.md` 섹션으로만 한다.
- 웹: 사이트·랜딩·포트폴리오 → `web`. 앱: 모바일·데스크톱 앱 화면 → `app`. 대시보드·포스터·인포그래픽 등은 기타.
- 웹 레퍼런스는 `reference-analysis`로 실측할 수 있고, 앱 레퍼런스는 대개 녹화·스크린샷 추정이다. `측정 방식`을 정직하게 적는다.

## 쓰는 법

- 저장·조회: `toolbelt:design-reference-capture`
- URL 실측과 토큰 초안: `design-generation/reference-analysis`
- 방향이 안 정해졌을 때: `design-interview`
