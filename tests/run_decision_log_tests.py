#!/usr/bin/env python3
"""decision-log decision_log.py 회귀 테스트 — 임시 폴더의 가짜 프로젝트에서만 실행한다.

    python3 tests/run_decision_log_tests.py     # 실패가 있으면 exit 1
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.realpath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPT = os.path.join(ROOT, "skills", "decision-log", "scripts", "decision_log.py")
CODEX_SCRIPT = os.path.join(ROOT, "codex", "skills", "decision-log", "scripts", "decision_log.py")
BASE = tempfile.mkdtemp(prefix="declogtest-")
PASS = FAIL = 0
N = 0


def check(name, ok, detail=""):
    global PASS, FAIL
    if ok:
        PASS += 1
    else:
        FAIL += 1
        print(f"  ❌ {name} {detail}")


def adr(n, title, status, extra="", head=None):
    h = head or f"# {n:04d}. {title}"
    return f"{h}\n\n- Status: {status}\n{extra}\n## 맥락\n\n내용\n\n## 결정\n\n내용\n"


def dec(n, title, status="Accepted", date="2026-11-01", extra="", fields=True):
    body = (f"- **Decision**: 결정\n- **Reason**: 이유\n- **Alternatives**: 대안\n- **Status**: {status}\n- **Date**: {date}\n"
            if fields else f"- **Status**: {status}\n")
    return f"## DEC-{n:03d}: {title}\n{body}{extra}\n"


def project(adrs=None, decs=None):
    global N
    N += 1
    root = os.path.join(BASE, f"p{N}")
    os.makedirs(os.path.join(root, "docs", "adr"))
    os.makedirs(os.path.join(root, ".agent"))
    for name, text in (adrs or {}).items():
        open(os.path.join(root, "docs", "adr", name), "w", encoding="utf-8").write(text)
    if decs is not None:
        open(os.path.join(root, ".agent", "DECISIONS.md"), "w", encoding="utf-8").write("# Decisions\n\n" + decs)
    return root


def run(root, *args, script=SCRIPT):
    return subprocess.run([sys.executable, "-I", script, args[0], "--root", root, *args[1:]], capture_output=True, text=True)


def codes(r):
    return re.findall(r"\[([A-Z-]+)\]", r.stdout)


def rd(root, rel):
    return open(os.path.join(root, rel), encoding="utf-8").read()


try:
    # ---- 1) 깨끗한 프로젝트
    root = project({"0001-a.md": adr(1, "첫 결정", "Accepted (2026-07-01)"),
                    "0002-b.md": adr(2, "둘째", "Accepted (2026-07-02)")},
                   dec(1, "하나") + dec(2, "둘"))
    r = run(root, "check")
    check("깨끗한 프로젝트: 통과", r.returncode == 0 and "문제 없음" in r.stdout and "ADR 2개, DEC 2개" in r.stdout, r.stdout)
    check("--json 출력", json.loads(run(root, "check", "--json").stdout)["checked"] == {"adr": 2, "dec": 2})
    r = run(os.path.join(BASE, "nope"), "check")
    check("검사 대상 없음: exit 2", r.returncode == 2)

    # ---- 2) 오류 감지
    def expect(name, root, code, rc=1):
        r = run(root, "check")
        check(f"{name}: {code}", r.returncode == rc and code in codes(r), r.stdout + r.stderr)

    expect("ADR 번호 중복", project({"0001-a.md": adr(1, "a", "Accepted (2026-07-01)"), "0001-b.md": adr(1, "b", "Accepted (2026-07-01)")}), "ADR-NUM-DUP")
    expect("파일·제목 번호 불일치", project({"0003-a.md": adr(3, "a", "Accepted (2026-07-01)", head="# 0004. a")}), "ADR-FILE-HEADER")
    expect("제목 줄 형식", project({"0001-a.md": "그냥 글\n\n- Status: Accepted (2026-07-01)\n"}), "ADR-NO-HEADER")
    expect("Status 줄 없음", project({"0001-a.md": "# 0001. a\n\n본문\n"}), "ADR-NO-STATUS")
    expect("대체한 ADR이 없음", project({"0001-a.md": adr(1, "a", "Superseded by 0009")}), "ADR-SUPERSEDED-TARGET")
    expect("Supersedes 대상 없음", project({"0002-a.md": adr(2, "a", "Accepted (2026-07-01)", "- Supersedes: ADR-0001\n")}), "ADR-SUPERSEDES-TARGET")
    expect("깨진 ADR 경로 인용", project({"0001-a.md": adr(1, "a", "Accepted (2026-07-01)", "- 관련: `docs/adr/0009-nope.md`\n")}), "ADR-REF-PATH")
    expect("DEC 번호 중복", project(None, dec(1, "a") + dec(1, "b")), "DEC-NUM-DUP")
    expect("DEC 제목 형식", project(None, "## DEC-x: 잘못\n- **Status**: Accepted\n"), "DEC-HEADING")
    expect("대체한 DEC이 없음", project(None, dec(1, "a", status="Superseded by DEC-009")), "DEC-SUPERSEDED-TARGET")
    expect("DEC의 깨진 ADR 경로", project({"0001-a.md": adr(1, "a", "Accepted (2026-07-01)")}, dec(1, "a", extra="- **Ref**: `docs/adr/0007-x.md`\n")), "DEC-REF-ADR-PATH")

    # ---- 3) 경고(통과하되 알림)
    def warns(name, root, code):
        r = run(root, "check")
        check(f"{name}: {code}", r.returncode == 0 and code in codes(r), r.stdout + r.stderr)

    warns("번호 빈틈", project({"0001-a.md": adr(1, "a", "Accepted (2026-07-01)"), "0003-b.md": adr(3, "b", "Accepted (2026-07-01)")}), "ADR-GAP")
    warns("Accepted에 날짜 없음", project({"0001-a.md": adr(1, "a", "Accepted")}), "ADR-NO-DATE")
    warns("자리표시 남음", project({"0001-a.md": adr(1, "a", "Accepted (2026-07-01)", "\n<채우지 않은 자리>\n")}), "ADR-PLACEHOLDER")
    warns("알 수 없는 ADR 상태", project({"0001-a.md": adr(1, "a", "Maybe")}), "ADR-STATUS-VOCAB")
    warns("대체 양방향 표기 없음", project({"0001-a.md": adr(1, "a", "Superseded by 0002"), "0002-b.md": adr(2, "b", "Accepted (2026-07-01)")}), "ADR-SUPERSEDES-REVERSE")
    warns("DEC 필드 비어 있음", project(None, dec(1, "a", fields=False)), "DEC-FIELD")
    warns("DEC 번호 빈틈", project(None, dec(1, "a") + dec(4, "b")), "DEC-GAP")
    warns("DEC 순서", project(None, dec(2, "a") + dec(1, "b")), "DEC-ORDER")
    warns("DEC 알 수 없는 상태", project(None, dec(1, "a", status="Weird")), "DEC-STATUS-VOCAB")
    warns("같은 제목", project(None, dec(1, "같은 제목") + dec(2, "같은 제목")), "DUP-TITLE")
    # 새 쪽이 본문에 옛 번호를 언급하면 양방향 경고를 내지 않는다
    r = run(project({"0001-a.md": adr(1, "a", "Superseded by 0002"), "0002-b.md": adr(2, "b", "Accepted (2026-07-01)", "- 관련: ADR-0001을 대체\n")}), "check")
    check("본문에 옛 번호가 있으면 양방향 경고 없음", "ADR-SUPERSEDES-REVERSE" not in codes(r), r.stdout)
    # 실제 형식 변형: '# ADR-0016: …' 머리, 날짜 없는 Superseded
    r = run(project({"0016-x.md": adr(16, "x", "Superseded by 0017", head="# ADR-0016: Old title"), "0017-y.md": adr(17, "y", "Accepted (2026-07-27)", "- Supersedes: ADR-0016\n")}), "check")
    check("'# ADR-NNNN:' 머리와 Superseded 상태 허용", r.returncode == 0 and "문제 없음" in r.stdout, r.stdout)

    # ---- 4) new-adr
    root = project({"0001-a.md": adr(1, "첫", "Accepted (2026-07-01)")})
    r = run(root, "new-adr", "Use SQLite for storage", "--date", "2026-11-07")
    f = os.path.join(root, "docs", "adr", "0002-use-sqlite-for-storage.md")
    check("new-adr: 다음 번호·slug 자동", r.returncode == 0 and os.path.isfile(f), r.stderr)
    txt = rd(root, "docs/adr/0002-use-sqlite-for-storage.md")
    check("new-adr: 머리·상태 형식", txt.startswith("# 0002. Use SQLite for storage\n") and "- Status: Proposed\n" in txt and "## 맥락" in txt and "## 검토한 대안" in txt)
    check("new-adr: 만든 직후 검사 통과(Proposed)", run(root, "check").returncode == 0)
    r = run(root, "new-adr", "한글 제목")
    check("한글 제목은 --slug 필요", r.returncode == 1 and "--slug" in r.stderr, r.stderr)
    r = run(root, "new-adr", "한글 제목", "--slug", "korean-title", "--status", "Accepted", "--date", "2026-11-07")
    check("new-adr --slug --status Accepted", r.returncode == 0 and "- Status: Accepted (2026-11-07)" in rd(root, "docs/adr/0003-korean-title.md"), r.stderr)
    check("Accepted로 만들면 자리표시 경고", "ADR-PLACEHOLDER" in codes(run(root, "check")))
    before = sorted(os.listdir(os.path.join(root, "docs", "adr")))
    r = run(root, "new-adr", "dry", "--slug", "dry-run", "--dry-run")
    check("--dry-run은 쓰지 않음", r.returncode == 0 and sorted(os.listdir(os.path.join(root, "docs", "adr"))) == before and "[dry-run]" in r.stdout)
    check("잘못된 --status", run(root, "new-adr", "x", "--slug", "x", "--status", "Weird").returncode == 1)
    check("잘못된 --date", run(root, "new-adr", "x", "--slug", "x", "--date", "2026-13-40").returncode == 1)
    check("ADR 폴더 없음", run(os.path.join(BASE, "nodir"), "new-adr", "x", "--slug", "x").returncode == 1)
    leftovers = [n for n in os.listdir(os.path.join(root, "docs", "adr")) if ".tmp-decision-log" in n]
    check("임시 파일이 남지 않음", not leftovers, str(leftovers))
    root_e = project()
    r = run(root_e, "new-adr", "First", "--slug", "first")
    check("빈 폴더에서는 0001부터", r.returncode == 0 and os.path.isfile(os.path.join(root_e, "docs", "adr", "0001-first.md")))

    # ---- 5) new-dec
    root = project(None, dec(1, "하나") + dec(2, "둘"))
    r = run(root, "new-dec", "새 결정", "--date", "2026-11-07")
    check("new-dec: 다음 번호", r.returncode == 0 and r.stdout.strip() == "DEC-003", r.stdout + r.stderr)
    t = rd(root, ".agent/DECISIONS.md")
    check("new-dec: 항목 형식과 구분", "\n## DEC-003: 새 결정\n- **Decision**:\n" in t and "- **Status**: Accepted\n- **Date**: 2026-11-07\n" in t and "\n\n## DEC-003" in t)
    check("new-dec 직후 빈 필드 경고", "DEC-FIELD" in codes(run(root, "check")))
    root2 = project()
    r = run(root2, "new-dec", "없는 파일")
    check("결정 파일 없으면 오류", r.returncode == 1 and "--create" in r.stderr, r.stderr)
    r = run(root2, "new-dec", "처음", "--create", "--date", "2026-11-07")
    check("--create로 최소 파일 생성", r.returncode == 0 and rd(root2, ".agent/DECISIONS.md").startswith("# Decisions\n") and "DEC-001" in r.stdout, r.stderr)
    root3 = project(None, dec(99, "많은") + dec(100, "번호"))
    check("번호 폭 확장(100 → 101)", run(root3, "new-dec", "다음").stdout.strip() == "DEC-101")

    # ---- 6) set-status
    root = project({"0001-a.md": adr(1, "a", "Proposed")}, dec(1, "하나", status="Proposed"))
    r = run(root, "set-status", "adr", "1", "Accepted", "--date", "2026-11-07")
    check("set-status adr → Accepted(날짜)", r.returncode == 0 and "- Status: Accepted (2026-11-07)" in rd(root, "docs/adr/0001-a.md"), r.stderr)
    r = run(root, "set-status", "dec", "1", "Deprecated")
    t = rd(root, ".agent/DECISIONS.md")
    check("set-status dec → Deprecated", r.returncode == 0 and "- **Status**: Deprecated\n" in t and "- **Decision**: 결정" in t, r.stderr)
    check("Superseded는 set-status로 못 바꿈", run(root, "set-status", "adr", "1", "Superseded").returncode == 1)
    check("없는 번호", run(root, "set-status", "adr", "9", "Accepted").returncode == 1)

    # ---- 7) supersede
    root = project({"0001-a.md": adr(1, "a", "Accepted (2026-07-01)"), "0002-b.md": adr(2, "b", "Accepted (2026-07-02)")})
    r = run(root, "supersede", "adr", "1", "2")
    check("supersede adr 성공", r.returncode == 0, r.stderr)
    check("옛 ADR 상태 줄", "- Status: Superseded by 0002\n" in rd(root, "docs/adr/0001-a.md"))
    check("새 ADR에 Supersedes 줄", "- Supersedes: ADR-0001\n" in rd(root, "docs/adr/0002-b.md"))
    check("대체 후 검사 통과", run(root, "check").returncode == 0 and "문제 없음" in run(root, "check").stdout)
    check("이미 대체된 것은 거부", run(root, "supersede", "adr", "1", "2").returncode == 1)
    check("같은 번호 거부", run(root, "supersede", "adr", "2", "2").returncode == 1)
    root = project({"0001-a.md": adr(1, "a", "Accepted (2026-07-01)"), "0002-b.md": adr(2, "b", "Accepted (2026-07-02)"), "0003-c.md": adr(3, "c", "Accepted (2026-07-03)")})
    run(root, "supersede", "adr", "1", "3")
    run(root, "supersede", "adr", "2", "3")
    check("여러 ADR을 대체하면 Supersedes에 이어 붙임", "- Supersedes: ADR-0001, ADR-0002\n" in rd(root, "docs/adr/0003-c.md"), rd(root, "docs/adr/0003-c.md")[:200])
    root = project(None, dec(1, "옛") + dec(2, "새"))
    r = run(root, "supersede", "dec", "1", "2")
    t = rd(root, ".agent/DECISIONS.md")
    check("supersede dec 성공", r.returncode == 0 and "- **Status**: Superseded by DEC-002\n" in t and "- **Supersedes**: DEC-001\n" in t, r.stderr + t)
    check("DEC 대체 후 검사 통과", run(root, "check").returncode == 0 and "문제 없음" in run(root, "check").stdout)
    before = rd(root, ".agent/DECISIONS.md")
    r = run(root, "supersede", "dec", "1", "2", "--dry-run")
    check("supersede --dry-run은 쓰지 않음", rd(root, ".agent/DECISIONS.md") == before)
    check("없는 DEC 번호", run(root, "supersede", "dec", "1", "9").returncode == 1)

    # ---- 8) 이식성: Codex 사본이 있으면 동일해야 함
    if os.path.isfile(CODEX_SCRIPT):
        check("Codex 사본 스크립트가 Claude 판과 동일", open(SCRIPT, "rb").read() == open(CODEX_SCRIPT, "rb").read())
finally:
    shutil.rmtree(BASE, ignore_errors=True)

print(f"\ndecision-log: {PASS} 통과, {FAIL} 실패")
sys.exit(1 if FAIL else 0)
