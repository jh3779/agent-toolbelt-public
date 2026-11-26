#!/usr/bin/env python3
"""dev-planner build_planner.py 회귀 테스트 — 임시 폴더에서만 실행한다.

    python3 tests/run_dev_planner_tests.py     # 실패가 있으면 exit 1
"""
import copy
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.realpath(os.path.join(os.path.dirname(__file__), ".."))
SKILL = os.path.join(ROOT, "skills", "dev-planner")
BUILD = os.path.join(SKILL, "scripts", "build_planner.py")
TEMPLATE = os.path.join(SKILL, "assets", "planner.template.html")
EXAMPLE = os.path.join(SKILL, "references", "example-plan.json")
BASE = tempfile.mkdtemp(prefix="plannertest-")
PASS = FAIL = 0
N = 0


def check(name, ok, detail=""):
    global PASS, FAIL
    if ok:
        PASS += 1
    else:
        FAIL += 1
        print(f"  ❌ {name} {detail}")


def plan():
    return copy.deepcopy(json.load(open(EXAMPLE, encoding="utf-8")))


def write_plan(p):
    global N
    N += 1
    path = os.path.join(BASE, f"plan{N}.json")
    json.dump(p, open(path, "w", encoding="utf-8"), ensure_ascii=False)
    return path


def run(p, *args):
    path = p if isinstance(p, str) else write_plan(p)
    return subprocess.run([sys.executable, "-I", BUILD, path, *args], capture_output=True, text=True)


try:
    # 1) 예시 계획: 검증과 빌드
    r = run(EXAMPLE, "--check")
    check("예시 계획 검증 통과", r.returncode == 0, r.stderr)
    out = os.path.join(BASE, "out.html")
    nm = os.path.join(BASE, "notion.md")
    r = run(EXAMPLE, "--out", out, "--notion-md", nm)
    check("빌드 성공", r.returncode == 0, r.stderr)
    html = open(out, encoding="utf-8").read()
    check("플레이스홀더가 남지 않음", not re.search(r"__PLAN_JSON__|__TITLE__|__SUBTITLE__", html))
    check("제목이 들어감", "<title>사이드 프로젝트 3주 스프린트 플래너</title>" in html)
    check("기본 출력은 문서 틀 없이 조각(title로 시작)", html.startswith("<title>"))
    m = re.search(r"const PLAN = (\{.*?\});\n", html, re.S)
    check("PLAN JSON이 파싱됨", bool(m) and json.loads(m.group(1).replace("<\\/", "</"))["tasks"][0]["id"] == "t1109")
    if shutil.which("node"):
        js = re.search(r"<script>\n(.*)\n</script>", html, re.S).group(1)
        jp = os.path.join(BASE, "built.js")
        open(jp, "w", encoding="utf-8").write(js)
        r = subprocess.run(["node", "--check", jp], capture_output=True, text=True)
        check("빌드 결과 JS 문법", r.returncode == 0, r.stderr)
        tp = open(TEMPLATE, encoding="utf-8").read()
        js_t = re.search(r"<script>\n(.*)\n</script>", tp, re.S).group(1).replace("/*__PLAN_JSON__*/null", "{}")
        jp2 = os.path.join(BASE, "tpl.js")
        open(jp2, "w", encoding="utf-8").write(js_t)
        r = subprocess.run(["node", "--check", jp2], capture_output=True, text=True)
        check("템플릿 JS 문법", r.returncode == 0, r.stderr)
    r = run(EXAMPLE, "--out", os.path.join(BASE, "s.html"), "--standalone")
    check("--standalone은 문서 틀로 감쌈", open(os.path.join(BASE, "s.html"), encoding="utf-8").read().startswith("<!doctype html>") and r.returncode == 0)

    # 2) 템플릿에 특정 프로젝트의 개인·고유 정보가 없음
    tp = open(TEMPLATE, encoding="utf-8").read()
    leak_patterns = {
        "이메일 주소": r"[\w.+-]+@[\w-]+(\.[\w-]+)*\.[A-Za-z]{2,}",
        "전화번호": r"(?<!\d)0\d{1,2}-\d{3,4}-\d{4}(?!\d)",
        "32자리 16진수 id": r"\b[0-9a-fA-F]{8}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{12}\b",
        "아티팩트·노션 주소": r"claude\.ai/artifact/|notion\.(so|com)/",
        "한글 학교·기관 이름": r"(대학교|동서대|교육원)",
    }
    for name, rx in leak_patterns.items():
        check(f"템플릿에 {name} 없음", not re.search(rx, tp))

    # 3) 노션 마크다운: 앱의 파싱 정규식과 일치, 요일 계산
    md = open(nm, encoding="utf-8").read()
    rx = re.compile(r"- \[( |x)\] <b>([^<]+)</b>([^\n]*)")
    keys = [x.group(2) for x in rx.finditer(md)]
    check("체크박스 줄 수 = 작업 수", len(keys) == 15, str(len(keys)))
    check("2026-11-09는 월요일", "11/9 (월) 저장소와 실행 환경" in keys, str(keys[:2]))
    check("개발일지 제목 포함", "## 개발일지" in md)

    # 4) capabilities
    r = run(EXAMPLE, "--out", os.path.join(BASE, "c.html"))
    cap = json.loads(r.stdout.strip().splitlines()[-1].split("capabilities: ", 1)[1])
    check("노션 없으면 db·sample만", cap == {"db": {}, "sample": {}}, str(cap))
    p = plan()
    p["notion"] = {"pageId": "0123456789abcdef0123456789abcdef", "url": "https://example.com/p"}
    r = run(p, "--out", os.path.join(BASE, "c2.html"))
    cap = json.loads(r.stdout.strip().splitlines()[-1].split("capabilities: ", 1)[1])
    check("노션 있으면 mcp 선언", cap["mcp"]["servers"][0] == {"server": "Notion", "tools": ["notion-fetch", "notion-update-page"]}, str(cap))

    # 5) 검증 오류(쓰지 않고 exit 1)
    def bad(name, mutate, needle):
        p = plan()
        mutate(p)
        o = os.path.join(BASE, f"bad{abs(hash(name))}.html")
        r = run(p, "--out", o)
        check(f"오류: {name}", r.returncode == 1 and needle in r.stderr and not os.path.exists(o), r.stderr[-200:])

    bad("id 중복", lambda p: p["tasks"][1].update(id="t1109"), "중복")
    bad("잘못된 날짜", lambda p: p["tasks"][0].update(date="2026-13-40"), "date")
    bad("없는 주차", lambda p: p["tasks"][0].update(week=9), "week")
    bad("끝 기준 없음", lambda p: p["tasks"][0].update(doneBy=""), "doneBy")
    bad("제목에 <", lambda p: p["tasks"][0].update(title="a<b"), "title")
    bad("없는 doneTask", lambda p: p.update(stats=[{"label": "x", "date": "2026-11-13", "doneTask": "nope"}]), "doneTask")
    bad("stats 5개", lambda p: p.update(stats=[{"label": str(i), "date": "2026-11-13"} for i in range(5)]), "stats")
    bad("http 아닌 링크", lambda p: p.update(links=[{"label": "x", "url": "javascript:alert(1)"}]), "links")
    bad("노션 pageId 형식", lambda p: p.update(notion={"pageId": "abc"}), "pageId")
    bad("storageKey 형식", lambda p: p.update(storageKey="Bad Key!"), "storageKey")
    bad("start > end", lambda p: p.update(start="2026-12-31"), "start")
    bad("같은 날짜·제목", lambda p: p["tasks"][1].update(date=p["tasks"][0]["date"], title=p["tasks"][0]["title"]), "같은 날짜")
    r = run(os.path.join(BASE, "nope.json"), "--check")
    check("없는 파일: exit 1", r.returncode == 1 and "Traceback" not in r.stderr, r.stderr)

    # 6) 경고(계속 진행)
    p = plan()
    p["tasks"][0]["detail"] = "문의: someone@example.com, 010-1234-5678"
    p["tasks"][1]["date"] = "2026-11-14"  # 토요일
    r = run(p, "--check")
    check("개인 정보 형태 경고(이메일)", r.returncode == 0 and "이메일" in r.stdout, r.stdout)
    check("개인 정보 형태 경고(전화번호)", "전화번호" in r.stdout)
    check("주말 경고", "주말" in r.stdout)
    p = plan()
    p["tasks"][0]["title"] = "목록 *굵게* 만들기"
    r = run(p, "--check")
    check("마크다운 특수문자 경고", r.returncode == 0 and "특수문자" in r.stdout, r.stdout)

    # 7) 스크립트 종료 태그가 본문에 있어도 안전
    p = plan()
    p["tasks"][0]["detail"] = "나쁜 입력 </script><b>x</b> <!-- y"
    o = os.path.join(BASE, "xss.html")
    r = run(p, "--out", o)
    h = open(o, encoding="utf-8").read()
    check("</script> 이스케이프", r.returncode == 0 and "</script><b>x" not in h and "<!-- y" not in h)
    p = plan()
    p["title"] = 'A & "B" <i>'
    o = os.path.join(BASE, "t.html")
    run(p, "--out", o)
    h = open(o, encoding="utf-8").read()
    check("제목 HTML 이스케이프", "<title>A &amp; &quot;B&quot; &lt;i&gt;</title>" in h and "<h1>A &amp;" in h)

    # 8) 날짜 이동
    o = os.path.join(BASE, "shift.html")
    nm2 = os.path.join(BASE, "shift.md")
    r = run(EXAMPLE, "--out", o, "--notion-md", nm2, "--shift-to", "2026-11-16")
    h = open(o, encoding="utf-8").read()
    pj = json.loads(re.search(r"const PLAN = (\{.*?\});\n", h, re.S).group(1).replace("<\\/", "</"))
    check("시작일 이동", r.returncode == 0 and pj["start"] == "2026-11-16" and pj["tasks"][0]["date"] == "2026-11-16", r.stderr)
    check("주 범위 자동 계산", pj["weeks"][0]["range"] == "11/16~20", pj["weeks"][0]["range"])
    check("같은 요일 이동은 요일 경고 없음", "요일이 원래" not in r.stdout)
    r = run(EXAMPLE, "--check", "--shift-to", "2026-11-17")
    check("요일이 다른 이동은 경고", "요일" in r.stdout, r.stdout)
    r = run(EXAMPLE, "--check", "--shift-to", "내일")
    check("잘못된 --shift-to는 exit 1", r.returncode == 1)

    r = run(EXAMPLE)
    check("--out·--check 모두 없으면 exit 1", r.returncode == 1)
finally:
    shutil.rmtree(BASE, ignore_errors=True)

print(f"\ndev-planner: {PASS} 통과, {FAIL} 실패")
sys.exit(1 if FAIL else 0)
