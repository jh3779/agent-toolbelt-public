#!/usr/bin/env python3
"""traffic-control.py 회귀 테스트 — 임시 디렉터리/임시 git 저장소에서만 실행한다.

    python3 tests/run_traffic_control_tests.py     # 실패가 있으면 exit 1

케이스 출처: 2026-10-30 독립 재감사(조용한 실패) + 직접 재현.
"""
import datetime
import json
import os
import subprocess
import sys
import tempfile
import shutil

os.environ["GIT_CONFIG_GLOBAL"] = os.devnull
os.environ["GIT_CONFIG_NOSYSTEM"] = "1"
TC = os.path.realpath(os.path.join(os.path.dirname(__file__), "..", "hooks", "traffic-control.py"))
BASE = tempfile.mkdtemp(prefix="tctest-")
PASS = FAIL = 0
N = 0


def check(name, ok):
    global PASS, FAIL
    if ok:
        PASS += 1
    else:
        FAIL += 1
        print(f"  ❌ {name}")


def git(cwd, *a):
    return subprocess.run(["git", "-C", cwd, "-c", "user.email=a@b", "-c", "user.name=t", *a], capture_output=True, text=True)


def project(handoff=None, context=None, commits=1, bom=False):
    """임시 프로젝트(git 저장소 + .agent/). handoff 안의 {H} 는 현재 HEAD 짧은 해시로 치환한다."""
    global N
    N += 1
    d = os.path.join(BASE, f"p{N}")
    os.makedirs(os.path.join(d, ".agent"))
    git(d, "init", "-q")
    for i in range(commits):
        git(d, "commit", "-q", "--allow-empty", "-m", f"c{i}")
    h = git(d, "rev-parse", "--short", "HEAD").stdout.strip()
    enc = "utf-8-sig" if bom else "utf-8"
    if handoff is not None:
        open(os.path.join(d, ".agent", "HANDOFF.md"), "w", encoding=enc).write(handoff.replace("{H}", h))
    if context is not None:
        open(os.path.join(d, ".agent", "PROJECT_CONTEXT.md"), "w", encoding="utf-8").write(context)
    return d, h


def run(d, env=None):
    p = subprocess.run([sys.executable, TC], input=json.dumps({"cwd": d}), capture_output=True, text=True, env={**os.environ, **(env or {})})
    if not p.stdout.strip():
        return ""
    return json.loads(p.stdout)["hookSpecificOutput"]["additionalContext"]


FRESH = "## Constraints\nx\n\n_마지막 검토: " + datetime.date.today().isoformat() + "_\n"


def old_date(days):
    return (datetime.date.today() - datetime.timedelta(days=days)).isoformat()


def main():
    print("== HEAD 해시 대조")
    for fmt in ("HEAD `{H}`", "HEAD: {H}", "**HEAD** `{H}`", "HEAD {H}", "커밋 `{H}`", "`master` = `{H}`", "main({H})"):
        d, _ = project(f"## Current State\n{fmt}\n", FRESH)
        t = run(d)
        check(f"일치 인식: {fmt}", "불일치 경고" not in t)
    d, h = project("## Current State\nHEAD `{H}`\n", FRESH)
    git(d, "add", "-f", ".agent")
    git(d, "commit", "-q", "-m", "checkpoint")
    check(".agent 만 바꾼 커밋 뒤에는 경고 없음", "불일치 경고" not in run(d))
    open(os.path.join(d, "code.txt"), "w").write("x")
    git(d, "add", "code.txt")
    git(d, "commit", "-q", "-m", "code")
    t = run(d)
    check("코드 커밋 뒤에는 경고(커밋 1개)", "불일치 경고" in t and "변경 커밋이 1개" in t)
    d, _ = project("## Current State\n그냥 서술만 있음\n", FRESH)
    check("해시 미인식이면 '점검 안 됨' 알림", "HEAD 해시 점검 안 됨" in run(d))
    d, _ = project("## Current State\nHEAD `deadbee1`\n", FRESH)
    check("저장소에 없는 해시", "이 저장소에 없다" in run(d))
    d, _ = project("## Current State\n날짜 HEAD 20261029 기준\n", FRESH)
    t = run(d)
    check("숫자만인 값(날짜)은 해시로 오인하지 않음", "이 저장소에 없다" not in t and "점검 안 됨" in t)
    d, h = project("## Current State\nHEAD `{H}` — 이전 커밋 `1234abc`\n", FRESH, commits=2)
    check("HEAD 라고 적은 해시를 우선(뒤에 다른 해시가 있어도 일치로 판정)", "불일치 경고" not in run(d))
    d, h = project("## Current State\nHEAD `1234abc` — 직전 커밋 `{H}`\n", FRESH, commits=2)
    check("현재 HEAD 가 다른 자리에 적혀 있어도 낡은 HEAD 표기는 잡는다", "불일치 경고" in run(d))
    d = os.path.join(BASE, "unborn")
    os.makedirs(os.path.join(d, ".agent"))
    git(d, "init", "-q")
    open(os.path.join(d, ".agent", "HANDOFF.md"), "w").write("## Current State\nHEAD `abc1234`\n")
    open(os.path.join(d, ".agent", "PROJECT_CONTEXT.md"), "w").write(FRESH)
    check("커밋 없는 저장소는 'HEAD' 문자열 오경고가 없음", "실제 HEAD `HEAD`" not in run(d))
    d = os.path.join(BASE, "nogit")
    os.makedirs(os.path.join(d, ".agent"))
    open(os.path.join(d, ".agent", "HANDOFF.md"), "w").write("## Current State\nHEAD `abc1234`\n")
    open(os.path.join(d, ".agent", "PROJECT_CONTEXT.md"), "w").write(FRESH)
    t = run(d)
    check("git 이 아니면 '변경 0개'가 아니라 조회 실패로 표시", "조회 실패" in t and "변경 항목 0개" not in t)

    print("== 섹션 파싱")
    d, _ = project("## 1. Current Objective\n번호 붙은 제목 본문\n\n## **Next Action**\n굵은 제목 본문\n", FRESH)
    t = run(d)
    check("번호·굵게 표시된 제목 인식", "번호 붙은 제목 본문" in t and "굵은 제목 본문" in t)
    d, _ = project("## Current Objective\n첫 섹션\n\n```\n## 코드 안의 제목\n```\n\n계속\n", FRESH, bom=True)
    t = run(d)
    check("BOM 이 있어도 첫 섹션 인식", "첫 섹션" in t)
    check("코드 펜스 안의 ## 는 섹션을 가르지 않음", "계속" in t)
    d, _ = project("## Open Issues\n앞\n\n## Open Issues\n뒤\n", FRESH)
    t = run(d)
    check("같은 제목이 반복돼도 앞 내용을 잃지 않음", "앞" in t and "뒤" in t)
    d = os.path.join(BASE, "badbytes")
    os.makedirs(os.path.join(d, ".agent"))
    git(d, "init", "-q")
    open(os.path.join(d, ".agent", "PROJECT_CONTEXT.md"), "wb").write(b"## Constraints\n\xff\xfe bad\n")
    open(os.path.join(d, ".agent", "HANDOFF.md"), "w").write("## Current Objective\nok\n")
    check("잘못된 바이트가 있어도 주입이 사라지지 않음", "ok" in run(d))

    print("== 검토일")
    for label, ctx in (("ISO", f"## Constraints\nx\n\n_마지막 검토: {old_date(40)}_\n"),
                       ("굵게+일 표기", f"## Constraints\nx\n\n**마지막 검토일**: {old_date(40)}\n"),
                       ("점 표기", "## Constraints\nx\n\n_마지막 검토: " + old_date(40).replace("-", ".") + "_\n"),
                       ("한글 날짜", "## Constraints\nx\n\n_마지막 검토: " + (lambda dt: f"{dt.year}년 {dt.month}월 {dt.day}일")(datetime.date.today() - datetime.timedelta(days=40)) + "_\n"),
                       ("영문", f"## Constraints\nx\n\nLast reviewed: {old_date(40)}\n")):
        d, _ = project("## Current Objective\nx\n", ctx)
        check(f"40일 경과 경고: {label}", "40일 경과" in run(d))
    d, _ = project("## Current Objective\nx\n", f"## Constraints\nx\n\n_마지막 검토: {old_date(30)}_\n")
    check("정확히 30일은 경고 없음(31일부터)", "일 경과" not in run(d))
    d, _ = project("## Current Objective\nx\n", "## Constraints\nx\n")
    check("날짜를 못 찾으면 '점검 안 됨' 알림", "검토일 점검 안 됨" in run(d))
    d, _ = project("## Current Objective\nx\n", "## Constraints\nx\n\n_마지막 검토: 2026-13-45_\n")
    check("잘못된 날짜는 조용히 넘기지 않음", "올바른 날짜가 아니라" in run(d))
    filler = "가" * 2000
    d, _ = project("## Current Objective\nx\n", f"## Constraints\n예: 마지막 검토: 2020-01-01 형식\n{filler}\n_마지막 검토: {old_date(1)}_\n")
    check("본문 속 예시 문장의 날짜는 무시(푸터 기준)", "일 경과" not in run(d))

    print("== 길이 예산: 경고·git 상태·행동 지침은 항상 남는다")
    long_ctx = "## Constraints\n" + ("제약 항목 " * 500) + "\n\n## Agent Permissions\n" + ("권한 항목 " * 400) + f"\n\n_마지막 검토: {old_date(60)}_\n"
    long_handoff = "## Current Objective\n" + "목표 " * 400 + "\n\n## Open Issues\n" + "이슈 " * 600 + "\n\n## Current State\nHEAD `1234abc`\n"
    d, _ = project(long_handoff, long_ctx)
    t = run(d)
    check("긴 문서 + 경고 2건에서도 git 상태가 남음", "## 실제 git 상태" in t)
    check("행동 지침이 남음", "## 행동 지침" in t)
    check("경고가 남음", "불일치 경고" in t)
    check("잘린 곳에는 '…(생략)' 표시", "…(생략)" in t)
    check("총 길이 상한 준수", len(t) <= 6200)
    ap = "## Agent Permissions\n" + "".join(f"- 권한 규칙 {i}번: 이 항목은 안전장치 설명이다\n" for i in range(60))
    d, _ = project("## Current Objective\nx\n", FRESH + "\n" + ap)
    t = run(d)
    check("Agent Permissions 는 1200자를 넘어도 2400자까지 보존", "권한 규칙 40번" in t)

    print("== 로캘·읽기 전용")
    d, _ = project("## Current Objective\n한글 목표\n", FRESH)
    t = run(d, env={"LC_ALL": "en_US.ISO8859-1", "LANG": "en_US.ISO8859-1"})
    check("UTF-8 이 아닌 로캘에서도 주입이 사라지지 않음", "한글 목표" in t)
    before = subprocess.run(["ls", "-la", os.path.join(d, ".git")], capture_output=True, text=True).stdout
    run(d)
    check("실행이 .git 에 쓰기를 남기지 않음(index.lock 등)", not os.path.exists(os.path.join(d, ".git", "index.lock")))

    shutil.rmtree(BASE, ignore_errors=True)
    print(f"\n결과: 통과 {PASS} / 실패 {FAIL}")
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
