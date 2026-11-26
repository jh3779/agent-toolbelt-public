---
name: security-engagement-scope
description: "Use before giving any concrete security-testing help (vulnerability hunting, bug bounty, pentest, red team, exploit technique, payload, bypass) so the engagement type and authorization scope get confirmed FIRST, before technique. Not a technique library — it holds no payloads or attack procedures. Routes to the agent's own authorized-use rule and asks what is unclear instead of assuming. CTF/training platforms (DVWA, Juice Shop, Hacker101, testphp.vulnweb.com) skip the authorization check. Triggers: 버그바운티, 취약점 찾아줘, 펜테스트, 모의해킹, 레드팀, 이 사이트 뚫어줘, SQLi 찾기, XSS 테스트, bug bounty, pentest, red team, vulnerability hunting, exploit this, CTF."
metadata:
  origin: "self-written (2026-11-19), idea only (not content) from elementalsouls/Claude-BugHunter's skills/bb-methodology (PART 0: Mode Confirmation) and SECURITY.md, read on GitHub via gh api on 2026-11-19. That repo is dual-licensed (code MIT, skill content CC BY 4.0) and was not absorbed — only the 'confirm engagement type and scope before technique' structure inspired this skill. No upstream sentence, table or payload copied."
  status: "v1 - gate only. No attack techniques, payloads or bypass content. Narrow by design (decision 2026-11-19): the full upstream bundle (83 skills) was reviewed and not absorbed."
---

# security-engagement-scope — 기법보다 참여 유형·권한을 먼저 확인한다

보안 테스트·취약점 탐색 요청(버그바운티, 펜테스트, 레드팀, CTF, 자체 점검)이 오면 **공격 기법을 먼저 주지 않고, 참여 유형과 대상이 권한 범위 안에 있는지부터 확인**한다. 이 스킬은 공격 기법 자체를 담지 않는다 — "시작 전에 확인할 것"만 다룬다.

- 영감(콘텐츠 비복사): `elementalsouls/Claude-BugHunter`의 `skills/bb-methodology`(PART 0)와 `SECURITY.md`. 저장소는 MIT(코드)+CC BY 4.0(콘텐츠) 듀얼 라이선스(2026-11-19 확인, `gh api`로 읽음). 저장소 전체(83개 `hunt-*` 등 공격 기법·페이로드)는 **흡수하지 않기로 결정**했다 — toolbelt의 성격(개인 생산성 도구)과 다르고, 실제 버그바운티·펜테스트 활동 기록이 없으며, 통째로 베끼면 CC BY 4.0 저작자 표시 의무가 생기기 때문이다(2026-11-19 판단).

## 원칙

1. **참여 유형을 먼저 확정한다.** 버그바운티 프로그램(H1/Bugcrowd/Intigriti 등) / 레드팀 계약 / 펜테스트(서명된 SoW) / CTF·훈련 플랫폼 / 본인 소유 자산 / 보안 연구 중 어디에 해당하는지. 사용자 말에서 알 수 없으면 추측하지 않고 묻는다.
2. **참여 유형이 확정되기 전에는 구체적 공격 절차(페이로드, 우회법, 익스플로잇 단계별 명령)를 주지 않는다.** 이 스킬 자체도 그런 내용을 담지 않는다.
3. **범위(스코프)를 확인한다.** 대상 자산이 프로그램·SoW·RoE에 명시돼 있는지, 테스트 기간 안인지. 불명확하면 "범위를 먼저 확인해 달라"고 멈추고 서면 근거(프로그램 scope 페이지, SoW 문서)를 요청한다.
4. **CTF·공개 훈련 플랫폼은 권한 확인을 매번 하지 않는다.** DVWA, OWASP Juice Shop, Hacker101, `testphp.vulnweb.com` 같은 곳은 애초에 그런 용도로 열려 있다.
5. **참여 유형마다 "무엇이 결과물인가"가 다르다**는 것을 사용자에게 알린다(아래 표). 유형을 혼동하면 버그바운티에서 정보성(위생) 발견을 치명도처럼 보고하는 식의 실수가 난다.
6. **범위 밖이거나 권한이 불명확하면 중단한다.** 더 깊이 들어가 임팩트를 증명하려고 범위를 넘기지 않는다 — "증명을 위해 범위를 넘는다"는 선택지 자체가 없다.

## 참여 유형별 결과물 (무엇을 "발견"으로 치는가)

| 유형 | 결과물로 치는 것 | 치지 않는 것 |
|---|---|---|
| 버그바운티 (H1/Bugcrowd/Intigriti 등) | 임팩트가 구체적으로 입증된 버그 | 정보성 단독(EoL 표시만, 헤더 하나 누락 등 — 체인이 없으면) |
| 레드팀 계약 | 위생 발견 + 정찰 결과 + 방어 관찰 전부 | 없음 — "발견 없음"도 긍정적 방어 관찰로 보고 대상 |
| 펜테스트 (서명된 SoW) | SoW가 정한 범위·형식대로 | 범위 밖 자산, 서명되지 않은 테스트 |
| CTF·훈련 | 플래그·목표 달성 | — |
| 본인 소유 자산 | 발견한 것 전부 | — (단, 제3자 사용자 데이터가 섞여 있으면 그 부분은 레드팀 기준을 따른다) |

경계가 애매하면(예: "레드팀인데 임팩트 입증까지 요구"), 사용자에게 어느 쪽 기준인지 되묻는다.

## 하지 않는 것

- 구체적 공격 기법·페이로드·우회표·익스플로잇 체인을 담지 않는다(의도적 — 2026-11-19 결정).
- 권한 확인 없이 실제 운영 중인 대상에 대한 다음 단계를 제안하지 않는다.
- 사용자가 CTF/훈련이라고 이미 밝힌 뒤에 매번 재확인하지 않는다(5번).
- 범위를 넘겨서라도 임팩트를 증명하자고 권하지 않는다.

## 한계

- 이 스킬은 게이트일 뿐이다. 게이트를 통과한 뒤의 실제 기법은 에이전트의 기본 지식이나 사용자가 따로 설치한 다른 도구에 의존하며, 이 스킬이 보장하지 않는다.
- 저장소 전체(83개 `hunt-*`, 엔터프라이즈 침투 체인, `cbh` CLI, MCP 등)는 검토했지만 흡수하지 않았다(2026-11-19). 실제로 그런 기법이 필요해지면 원본 저장소를 그때 직접 설치해 쓰는 쪽을 권한다 — 이 스킬이 그 대체물이 아니다.
- "서면 근거를 요청한다"고 적었지만, 그 근거가 진짜인지(위조된 scope 페이지 등) 검증하는 절차는 이 스킬에 없다.
