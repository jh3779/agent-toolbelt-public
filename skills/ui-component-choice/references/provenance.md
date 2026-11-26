# provenance — ui-component-choice

생성 경로: reel-to-skill 파이프라인 (2026-11-07), 후보 c4.

## 입력

- 사용자 소유 스크린샷 1장 (`IMG_9394.PNG`, 1170×2532). 릴스 한 장면이며 영상 구간이 아니라 정지 프레임이다.
- 화면에서 읽은 것: 제목은 "헷갈리는 UI 짝 9가지 / 닮았는데 이름은 달라요", 카드 9개의 이름 쌍(토글/체크박스, 라디오/체크박스, 탭/세그먼트, 모달/바텀시트, 토스트/스낵바, 툴팁/팝오버, 칩/배지, 스피너/스켈레톤, 스테퍼/슬라이더), 그리고 1번 카드가 강조된 상태의 캡션("누르자마자 바로 켜지는 건 토글" 취지).
- 1번 외의 설명, 나레이션, 애니메이션은 이 입력에 없다.

## 취급 원칙

- 릴스의 설명을 옮기지 않았다. SKILL.md의 규칙·실수·점검은 일반 UI 지식을 바탕으로 새로 쓴 것이다.
- 원본 영상·스크린샷은 스킬에 포함하지 않는다.

## 참고한 외부 자료 (3단계 조사 결과, 2026-11-07 조회)

- NN/g — Toggle-Switch Guidelines: https://www.nngroup.com/articles/toggle-switch-guidelines/ (직접 열람, 2018-07-29)
- Carbon Design System — Popover usage: https://carbondesignsystem.com/components/popover/usage/ (검색 결과로만 확인)
- Open UI — Skeleton research: https://open-ui.org/components/skeleton.research (직접 열람, 2023-03-22 갱신, 이름 비교 위주)
- 검색 결과로만 본 글: UX Collective(시트·다이얼로그·스낵바), UXtweak(체크박스 vs 토글), Medium(스낵바 vs 토스트)

## 공식 문서 대조 (2026-11-07)

- 조사 에이전트 3개가 49개 주장을 공식 문서와 대조했다. 지지 26, 부분 지지 19, 반박 1, 근거 없음 3.
- 반박: "바텀시트는 엄지가 닿는 곳" — NN/g 바텀시트 글(2023-06-11)이 "largely incorrect"라고 함. 별도 에이전트가 재확인.
- 재확인한 NN/g 글: 바텀시트(2023-06-11), 스켈레톤(2023-06-04 발행, 2026-09-02 재검토), 토글 스위치(2018-07-29).
- 주로 쓴 출처: Carbon Design System(체크박스·태그·콘텐츠 스위처·알림·툴팁·토글팁·팝오버·로딩·슬라이더·숫자 입력), Apple HIG(JSON 엔드포인트), Android 개발자 문서(Compose 배지·칩·슬라이더, Toast), material-components-android GitHub 문서, Flutter Tooltip 문서, MUI Snackbar, NN/g.
- 한계: Material Design 3 사이트(m3.material.io)는 본문이 로드되지 않았다. 레이아웃 이동 관련 주장은 web.dev를 열지 못해 삭제했다.
- 에이전트가 가져온 페이지는 제가 전부 직접 열어본 것이 아니다. 에이전트 보고를 기준으로 하되 위 NN/g 세 건은 재확인했다.

## 사용자 결정 (2026-11-07)

- 스피너/스켈레톤: 단일 모듈 처리는 NN/g(스피너), Carbon(카드는 스켈레톤), design-review(스켈레톤)가 갈렸다. 인터뷰에서 영역 성격으로 판단하되 충돌하면 design-review를 우선하기로 정했다. 이 결정은 공식 문서 대조 결과가 아니라 사용자 결정이다.

## 시중 조사 결론 (요약)

- 9쌍을 한꺼번에 다루는 스킬·레퍼런스는 찾지 못했다. 라이브러리 전용(shadcn, @loke/ui)과 플랫폼 전용(Apple HIG, Material 3)만 있었다.
- 내 모음집에서는 스피너/스켈레톤만 확실히 있고(`design-review/reference/operate.md:34`) 토스트/스낵바는 안드로이드 한정으로 일부 있었다.
- 조사 한계: GitHub 검색이 한도에 걸려 얇았고, 스킬 디렉터리는 웹 검색으로만 확인했다.
