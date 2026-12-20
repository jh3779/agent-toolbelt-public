# agent-toolbelt

Claude Code·Codex용 에이전트 스킬 모음 플러그인 `toolbelt` — 스킬 41개(Codex 38개), 리뷰 서브에이전트 6개(Claude 전용), SessionStart 훅 1개.
개인 작업 도구함을 공개용으로 덜어낸 사본이다. 아래 "포함하지 않은 것"을 먼저 읽는다.

## 설치

```bash
claude plugin marketplace add jh3779/agent-toolbelt-public
claude plugin install toolbelt@agent-toolbelt
```

Codex:

```bash
codex plugin marketplace add jh3779/agent-toolbelt-public
codex plugin add toolbelt@agent-toolbelt
```

로컬 시험: `claude --plugin-dir <이 폴더>` / 검증: `claude plugin validate <이 폴더>` / 테스트: `python3 tests/run_*_tests.py`

## 구성

| 경로 | 내용 |
|---|---|
| `skills/` | Claude용 스킬 41개 |
| `agents/` | Claude용 서브에이전트 6개(도구는 모두 Read·Grep·Glob·Bash뿐이라 파일 수정 도구가 없다). `code-reviewer`, `security-reviewer`, `pr-test-analyzer`, `silent-failure-hunter` 4개는 [ECC](https://github.com/affaan-m/ECC)(MIT)에서 가져와 고친 것이며 고지는 [NOTICE](NOTICE) 참고. `review-agent`(리뷰 작성)와 `review-verify-agent`(회의적 재검증·0~10점)는 직접 만든 한 쌍으로, 돌리는 절차는 `review-verify-loop` 스킬에 있다. Codex 플러그인에는 서브에이전트가 없다 |
| `codex/` | Codex용 플러그인(스킬 38개). Claude 사본과 **별도 파일**이며 자동 동기화하지 않는다 |
| `hooks/` | `traffic-control.py` SessionStart 훅 — 프로젝트의 `.agent/` 문서와 실제 git 상태를 세션 시작에 주입한다(읽기 전용, 실패해도 세션을 막지 않음) |
| `design-references/` | 디자인 레퍼런스 라이브러리의 빈 틀(`design-reference-capture` 스킬이 채운다) |
| `tests/` | 스크립트가 있는 스킬·훅의 테스트 |

## 스킬

| 스킬 | 설명(각 SKILL.md의 첫 문장) |
|---|---|
| `agent-self-evaluation` | Use after completing any non-trivial task. |
| `architecture-audit` | 프로젝트의 설계(데이터/스키마 생명주기, API·인터페이스 계약, 상태 머신, 실패·경계 처리, 결합도·확장성, 신뢰 경계)가 얼마나 견고한지 근거와 함께 감사하는 스킬. |
| `article-writing` | Write articles, guides, blog posts, tutorials, newsletter issues, and other long-form content in a distinctive voice derived from supplied examples or… |
| `canary-watch` | Use this skill to monitor and verify a deployed URL after releases — checks HTTP endpoints, SSE streams, static assets, console errors, and performanc… |
| `codebase-onboarding` | Analyze an unfamiliar codebase and generate a structured onboarding guide with architecture map, key entry points, conventions, and a starter CLAUDE.m… |
| `cognitive-teacher` | 코드 변경(커밋/브랜치/PR/diff)이나 서브시스템·개념을 "가르치는" 학습 문서(HTML)를 생성한다 — 배경→직관→인터랙티브 피규어→literate 코드 읽기→셀프 채점 퀴즈 구성. |
| `config-gc` | Garbage collection for your Claude Code configuration. |
| `context-budget` | Audits Claude Code context window consumption across custom agents, skills, MCP servers, and CLAUDE.md rules. |
| `cost-tracking` | Track and report Claude Code token usage, spending, and budgets from a local cost-metrics JSONL log. |
| `database-migrations` | Database migration best practices for schema changes, data migrations, rollbacks, and zero-downtime deployments across PostgreSQL, MySQL, and common O… |
| `decision-log` | Use when recording, superseding or auditing project decision records: ADRs (docs/adr/NNNN-slug.md) and the lightweight DEC log (.agent/DECISIONS.md). |
| `deep-research` | Multi-source deep research using firecrawl and exa MCPs. |
| `deployment-patterns` | Deployment workflows, CI/CD pipeline patterns, Docker containerization, health checks, rollback strategies, and production readiness checklists for we… |
| `design-reference-capture` | Use when the user wants to save a visual design reference (look and feel: palette roles, type hierarchy, layout, components, motion, mood) from a scre… |
| `dev-planner` | Use when the user wants an interactive day-by-day development planner page (Claude Artifact) for a fixed-length project or challenge: a task list with… |
| `doc-drift-check` | 마크다운 문서(DECISIONS.md, PRD, README 등) 안의 `file:line` 인용이 실제 코드베이스와 맞는지 결정론적으로 검사한다. |
| `documentation-lookup` | Use up-to-date library and framework docs via Context7 MCP instead of training data. |
| `e2e-testing` | Playwright E2E testing patterns, Page Object Model, configuration, CI/CD integration, artifact management, and flaky test strategies. |
| `earshot-audio` | Use when you must judge, choose, trim, verify or compare sound you cannot hear: picking a sound effect from candidates, finding the clean moment in a … |
| `github-ops` | GitHub repository operations, automation, and management. |
| `handoff` | > |
| `jsfxr-sfx` | Use when a game or small web project needs quick 8-bit / retro sound effects (coin pickup, jump, hit, laser, explosion, UI blip, click) made in code o… |
| `milestone-tutor` | 사용자가 어떤 주제·기획·시스템·코드베이스를 "제대로 이해하고 싶다"고 할 때, 전체 범위를 색출해 마일스톤으로 나누고, 마일스톤마다 비유·실제 데이터·확인 질문으로 하나씩 가르친 뒤, 중간평가 → 오답 재교육 → 최종평가까지 한 사이클로 진행하는 대화형 학습 스킬. |
| `parallel-execution-optimizer` | Use when the user wants a task done much faster through parallel work, concurrent agents, batched tool calls, isolated worktrees, or many independent … |
| `plan-gap-interview` | > |
| `production-audit` | Local-evidence production readiness audit for shipped apps, pre-launch reviews, post-merge checks, and "what breaks in prod?" questions without sendin… |
| `readable-review-findings` | 코드 리뷰·PR 리뷰·이슈 코멘트에서 지적사항(Finding)을 작성할 때, 주니어 개발자도 그대로 읽고 이해할 수 있게 쓰는 문체 규칙. |
| `reel-to-skill` | Use when the user has a screen recording (.mov/.mp4) of a reel or short tutorial video and wants to find out which tools, skills or techniques it show… |
| `review-verify-loop` | 코드 리뷰를 "작성 → 회의적 재검증(0~10점) → 미달이면 재작성"으로 돌려, 근거가 확인된 리뷰만 수정 단계로 넘기는 절차. |
| `security-engagement-scope` | Use before giving any concrete security-testing help (vulnerability hunting, bug bounty, pentest, red team, exploit technique, payload, bypass) so the… |
| `security-review` | Use this skill when adding authentication, handling user input, working with secrets, creating API endpoints, or implementing payment/sensitive featur… |
| `security-scan` | Manually audit your Claude Code / Codex configuration (~/.claude, ~/.codex, or a project's .claude/) for security vulnerabilities and misconfiguration… |
| `skill-stocktake` | Use when auditing Claude skills and commands for quality. |
| `split-instructions` | > |
| `structure-audit` | 프로젝트의 관심사 분리·파일 조직 품질을 근거와 함께 감사하는 스킬. |
| `tdd-workflow` | Use this skill when writing new features, fixing bugs, or refactoring code. |
| `traffic-control` | > |
| `ui-component-choice` | Use when designing, building or reviewing UI and you must pick between two look-alike components (toggle vs checkbox, radio vs checkbox, tabs vs segme… |
| `unified-notifications-ops` | Operate notifications as one coherent workflow across GitHub, Linear, desktop alerts, hooks, and connected communication surfaces (e.g. |
| `ux-law-ui-reviewer` | 웹·모바일·대시보드·게임 UI를 5가지 UX 법칙(힉·피츠·제이콥·근접성·폰 레스토프)으로 진단하고 심각도별 개선안을 날짜별 HTML 리뷰 파일로 기록한다. |
| `web-reach` | Fetch content Claude can't otherwise read easily — YouTube subtitles/transcripts (via yt-dlp) and RSS/Atom feed entries (via a stdlib-only parser). |

## 주의

- **호출 이름은 `toolbelt:<이름>`** 이다(예: `toolbelt:handoff`).
- **훅은 설치하면 모든 세션 시작에 실행된다.** 프로젝트에 `.agent/PROJECT_CONTEXT.md`나 `HANDOFF.md`가 없으면 아무것도 출력하지 않는다.
- Claude 스킬과 Codex 스킬은 서로 다른 사본이다. 한쪽을 고치면 다른 쪽도 사람이 확인해 반영해야 한다.
- 일부 스킬은 외부 도구(`earshot`, `jsfxr` 등)를 안내만 하며 코드를 포함하지 않는다. 설치·다운로드는 사용자 확인 후에만 하도록 적혀 있다.
- `earshot-audio`, `jsfxr-sfx`, `security-engagement-scope`의 외부 명령·API 설명은 문서 확인 기준이며 실제 실행으로 검증하지 않았다(각 SKILL.md "한계" 참고).

## 알려진 한계

- `design-reference-capture`, `ux-law-ui-reviewer`, `ui-component-choice`, `plan-gap-interview` 본문은 이 저장소에 **없는** 스킬(`design-review`, `design-generation`, `discovery-interview` 등)로 보내는 안내를 포함한다. 그 안내를 따를 스킬이 없으면 건너뛴다.
- 이 사본은 원본 비공개 저장소에서 기계적으로 덜어낸 것이다. 일부 스킬 본문에 작성 당시의 날짜·결정 번호가 그대로 남아 있다.

## 포함하지 않은 것

개인 인프라·개인 워크플로에 묶여 있거나 출처·라이선스를 이 저장소에서 보장할 수 없는 항목은 뺐다: 슬래시 커맨드, 위 6개 외의 서브에이전트(개인 작업 파이프라인 전용), 디자인 계열 스킬 일부(`design-review` 등), 개인 인프라·블로그 워크플로 스킬, 제3자 강의 요약 스킬, 개인 수집 레퍼런스 항목.

## 라이선스

MIT — [LICENSE](LICENSE). [ECC](https://github.com/affaan-m/ECC)(MIT)에서 가져와 고친 스킬 20개와 서드파티 자산의 고지는 [NOTICE](NOTICE) 참고. 해당 스킬의 `metadata.origin`에도 출처가 적혀 있다.
