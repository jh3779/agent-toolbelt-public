#!/usr/bin/env python3
"""개발 일정 JSON을 검증하고 플래너 아티팩트용 HTML(과 노션 체크리스트)을 만든다.

    python3 build_planner.py PLAN.json --check
    python3 build_planner.py PLAN.json --out planner.html [--notion-md notion.md] [--shift-to YYYY-MM-DD] [--standalone]

표준 라이브러리만 쓴다. 템플릿은 이 스킬의 assets/planner.template.html.
- 오류가 있으면 아무것도 쓰지 않고 exit 1.
- 경고(주말 작업일, 개인 정보처럼 보이는 값 등)는 출력만 하고 계속한다.
- 마지막 줄에 Artifact 도구에 넘길 capabilities JSON을 출력한다.
"""
import argparse
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "planner.template.html"
KO_DOW = ["월", "화", "수", "목", "금", "토", "일"]  # date.weekday(): 월=0
TOP_KEYS = {"title", "subtitle", "start", "end", "stats", "phases", "weeks", "tasks", "routine",
            "shrink", "coach", "suggestions", "links", "notion", "storageKey"}
ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,40}$")
KEY_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,30}$")
PAGE_RE = re.compile(r"^[0-9a-fA-F]{8}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{12}$")
MD_SPECIAL = re.compile(r"[*_\[\]`~\\|#>]")
PRIVACY = [
    ("이메일 주소", re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)*\.[A-Za-z]{2,}")),
    ("전화번호 형태", re.compile(r"(?<!\d)0\d{1,2}-\d{3,4}-\d{4}(?!\d)")),
    ("토큰·키 파라미터가 붙은 주소", re.compile(r"[?&](token|key|secret|auth)=", re.I)),
]
DEFAULT_SUGGESTIONS = [
    {"label": "오늘 뭐부터 하면 돼?", "q": "오늘 뭐부터 하면 돼? 하루 작업 시간 기준으로 순서 정해줘"},
    {"label": "이번 주 이정표까지 남은 일", "q": "이번 주 이정표까지 남은 일과 위험한 부분을 정리해줘"},
]


def md_long(d):
    return f"{d.month}/{d.day} ({KO_DOW[d.weekday()]})"


def parse_date(s):
    try:
        return dt.date.fromisoformat(s) if isinstance(s, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", s) else None
    except ValueError:
        return None


def nonempty(v):
    return isinstance(v, str) and v.strip() != ""


def walk_strings(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for v in o.values():
            yield from walk_strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from walk_strings(v)


def week_range(dates):
    a, b = min(dates), max(dates)
    return f"{a.month}/{a.day}~{b.day}" if (a.month == b.month) else f"{a.month}/{a.day}~{b.month}/{b.day}"


def validate(p):
    """(errors, warnings) — 둘 다 문자열 목록."""
    E, W = [], []
    if not isinstance(p, dict):
        return ["최상위는 JSON 객체여야 합니다."], W
    for k in p:
        if k not in TOP_KEYS:
            W.append(f"알 수 없는 최상위 키: {k} (무시됨)")
    if not nonempty(p.get("title")):
        E.append("title이 비어 있습니다.")
    start, end = parse_date(p.get("start")), parse_date(p.get("end"))
    if not start:
        E.append("start는 YYYY-MM-DD 형식이어야 합니다.")
    if not end:
        E.append("end는 YYYY-MM-DD 형식이어야 합니다.")
    if start and end and start > end:
        E.append("start가 end보다 늦습니다.")

    weeks = p.get("weeks")
    if not isinstance(weeks, list) or not weeks:
        E.append("weeks는 비어 있지 않은 목록이어야 합니다.")
        weeks = []
    for i, w in enumerate(weeks):
        pre = f"weeks[{i}]"
        if not isinstance(w, dict):
            E.append(f"{pre}는 객체여야 합니다.")
            continue
        for f in ("name", "label", "goal"):
            if not nonempty(w.get(f)):
                E.append(f"{pre}.{f}가 비어 있습니다.")
        md = parse_date(w.get("mDate"))
        if not md:
            E.append(f"{pre}.mDate는 YYYY-MM-DD 형식이어야 합니다.")
        elif start and end and not (start <= md <= end):
            W.append(f"{pre}.mDate가 start~end 밖입니다.")

    tasks = p.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        E.append("tasks는 비어 있지 않은 목록이어야 합니다.")
        tasks = []
    ids, keys, per_week, prev = set(), set(), {}, None
    for i, t in enumerate(tasks):
        pre = f"tasks[{i}]"
        if not isinstance(t, dict):
            E.append(f"{pre}는 객체여야 합니다.")
            continue
        tid = t.get("id")
        if not isinstance(tid, str) or not ID_RE.match(tid):
            E.append(f"{pre}.id는 영문으로 시작하는 영문·숫자·-·_ 이름이어야 합니다: {tid!r}")
        elif tid in ids:
            E.append(f"{pre}.id가 중복입니다: {tid}")
        else:
            ids.add(tid)
        d = parse_date(t.get("date"))
        if not d:
            E.append(f"{pre}.date는 YYYY-MM-DD 형식이어야 합니다.")
        title = t.get("title")
        if not nonempty(title):
            E.append(f"{pre}.title이 비어 있습니다.")
        else:
            if re.search(r"[<>\n]", title):
                E.append(f"{pre}.title에 <, >, 줄바꿈은 쓸 수 없습니다(노션 항목 키가 깨집니다).")
            if MD_SPECIAL.search(title):
                W.append(f"{pre}.title에 마크다운 특수문자가 있습니다. 노션에서 이스케이프되면 동기화가 어긋날 수 있어 피하는 편이 안전합니다(미확인).")
        if not nonempty(t.get("doneBy")):
            E.append(f"{pre}.doneBy(끝 기준)가 비어 있습니다. 작업마다 '언제 끝났다고 볼지'가 있어야 합니다.")
        wk = t.get("week")
        if not isinstance(wk, int) or isinstance(wk, bool) or not (0 <= wk < len(weeks)):
            E.append(f"{pre}.week는 0~{max(len(weeks) - 1, 0)} 사이 정수여야 합니다: {wk!r}")
        else:
            per_week.setdefault(wk, []).append(d)
        if d:
            if d.weekday() >= 5:
                W.append(f"{pre}({tid}) 날짜 {d}가 주말입니다. 플래너는 주말을 버퍼로 취급합니다.")
            if start and end and not (start <= d <= end) and t.get("grid") is not False:
                W.append(f"{pre}({tid}) 날짜 {d}가 start~end 밖입니다. 시작 전 준비 작업이면 grid:false를 쓰세요.")
            if prev and d < prev:
                W.append(f"{pre}({tid})가 앞 항목보다 날짜가 빠릅니다(정렬 권장).")
            prev = d
            if nonempty(title):
                key = f"{md_long(d)} {title}"
                if key in keys:
                    E.append(f"{pre}: 같은 날짜·제목의 항목이 이미 있습니다({key}).")
                keys.add(key)
    for i in range(len(weeks)):
        if not per_week.get(i):
            W.append(f"weeks[{i}]에 속한 작업이 없습니다.")

    stats = p.get("stats", [])
    if not isinstance(stats, list) or len(stats) > 4:
        E.append("stats는 최대 4개의 목록이어야 합니다.")
        stats = []
    for i, s in enumerate(stats):
        pre = f"stats[{i}]"
        if not isinstance(s, dict) or not nonempty(s.get("label")) or not parse_date(s.get("date")):
            E.append(f"{pre}는 label과 date(YYYY-MM-DD)가 있어야 합니다.")
            continue
        if s.get("doneTask") is not None and s["doneTask"] not in ids:
            E.append(f"{pre}.doneTask가 없는 작업 id입니다: {s['doneTask']}")

    for i, ph in enumerate(p.get("phases", []) or []):
        if not (isinstance(ph, dict) and parse_date(ph.get("from")) and parse_date(ph.get("to")) and nonempty(ph.get("label"))):
            E.append(f"phases[{i}]는 from·to(YYYY-MM-DD)와 label이 있어야 합니다.")

    r = p.get("routine")
    if r is not None:
        if not (isinstance(r, dict) and nonempty(r.get("title")) and isinstance(r.get("blocks"), list) and r["blocks"]):
            E.append("routine은 title과 비어 있지 않은 blocks가 있어야 합니다.")
        else:
            for i, b in enumerate(r["blocks"]):
                if not (isinstance(b, dict) and nonempty(b.get("label")) and isinstance(b.get("weight"), (int, float)) and b["weight"] > 0):
                    E.append(f"routine.blocks[{i}]는 label과 0보다 큰 weight가 있어야 합니다.")

    sh = p.get("shrink")
    if sh is not None:
        if not (isinstance(sh, dict) and isinstance(sh.get("items"), list) and sh["items"]
                and all(isinstance(x, dict) and nonempty(x.get("text")) for x in sh["items"])):
            E.append("shrink는 text가 있는 items 목록이 필요합니다.")

    for i, s in enumerate(p.get("suggestions", []) or []):
        if not (isinstance(s, dict) and nonempty(s.get("label")) and nonempty(s.get("q"))):
            E.append(f"suggestions[{i}]는 label과 q가 있어야 합니다.")
    for i, l in enumerate(p.get("links", []) or []):
        if not (isinstance(l, dict) and nonempty(l.get("label")) and isinstance(l.get("url"), str) and re.match(r"^https?://", l["url"])):
            E.append(f"links[{i}]는 label과 http(s) url이 있어야 합니다.")

    n = p.get("notion")
    if n is not None:
        if not (isinstance(n, dict) and isinstance(n.get("pageId"), str) and PAGE_RE.match(n["pageId"])):
            E.append("notion.pageId는 32자리 16진수(대시 있어도 됨)여야 합니다.")
        if isinstance(n, dict) and n.get("url") is not None and not (isinstance(n["url"], str) and re.match(r"^https?://", n["url"])):
            E.append("notion.url은 http(s) 주소여야 합니다.")
    sk = p.get("storageKey")
    if sk is not None and not (isinstance(sk, str) and KEY_RE.match(sk)):
        E.append("storageKey는 소문자·숫자·- 로 된 31자 이하 이름이어야 합니다.")

    seen = set()
    for s in walk_strings(p):
        for name, rx in PRIVACY:
            if rx.search(s) and (name, s) not in seen:
                seen.add((name, s))
                W.append(f"개인 정보처럼 보이는 값({name}): {s[:40]!r}… 공유할 아티팩트라면 빼는 편이 안전합니다.")
    return E, W


def normalize(p, shift_to=None):
    """기본값을 채우고(날짜 이동 포함) 템플릿에 넣을 계획 객체를 돌려준다."""
    p = json.loads(json.dumps(p))  # deep copy
    notes = []
    delta = None
    if shift_to is not None:
        delta = shift_to - parse_date(p["start"])
        sh = lambda s: (parse_date(s) + delta).isoformat()
        p["start"], p["end"] = sh(p["start"]), sh(p["end"])
        for w in p["weeks"]:
            w["mDate"] = sh(w["mDate"])
            if w.pop("range", None):
                notes.append("날짜를 옮겨서 weeks.range를 자동 계산으로 바꿨습니다.")
        for t in p["tasks"]:
            t["date"] = sh(t["date"])
        for s in p.get("stats", []) or []:
            s["date"] = sh(s["date"])
            if s.pop("when", None):
                notes.append("날짜를 옮겨서 stats.when을 날짜 표기로 바꿨습니다.")
        for ph in p.get("phases", []) or []:
            ph["from"], ph["to"] = sh(ph["from"]), sh(ph["to"])
    by_week = {}
    for t in p["tasks"]:
        by_week.setdefault(t["week"], []).append(parse_date(t["date"]))
    for i, w in enumerate(p["weeks"]):
        if not w.get("range") and by_week.get(i):
            w["range"] = week_range(by_week[i])
        w.setdefault("range", "")
    for s in p.get("stats", []) or []:
        s.setdefault("when", md_long(parse_date(s["date"])))
    p.setdefault("stats", [])
    p.setdefault("phases", [])
    p["suggestions"] = p.get("suggestions") or DEFAULT_SUGGESTIONS
    p["storageKey"] = p.get("storageKey") or "planner"
    if not nonempty(p.get("subtitle")):
        a, b = parse_date(p["start"]), parse_date(p["end"])
        p["subtitle"] = f"{md_long(a)} ~ {md_long(b)}"
    return p, notes


def inline_json(obj):
    s = json.dumps(obj, ensure_ascii=False)
    return s.replace("</", "<\\/").replace("<!--", "<\\!--").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def render_html(plan):
    tpl = TEMPLATE.read_text(encoding="utf-8")
    for ph in ("/*__PLAN_JSON__*/null", "__TITLE__", "__SUBTITLE__"):
        assert ph in tpl, f"템플릿에 {ph}가 없습니다."
    out = tpl.replace("/*__PLAN_JSON__*/null", inline_json(plan))
    out = out.replace("__TITLE__", html.escape(plan["title"])).replace("__SUBTITLE__", html.escape(plan["subtitle"]))
    assert "__PLAN_JSON__" not in out
    return out


STANDALONE_HEAD = ('<!doctype html><html lang="ko"><head><meta charset="utf-8">'
                   '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><style>'
                   ':root{color-scheme:light;box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}'
                   'html{scroll-padding-top:env(safe-area-inset-top,0px)}'
                   'body{margin:0;padding:0;font:14px -apple-system,BlinkMacSystemFont,sans-serif;background:#fff;color:#000}'
                   'img{max-width:100%}[hidden]:not([hidden=until-found i]){display:none!important}'
                   '</style></head><body>\n')


def render_notion(plan):
    L = [f"# {plan['title']}", "",
         "> 이 페이지의 체크박스는 플래너 아티팩트와 맞춰집니다. 체크박스 줄의 형식과 제목(굵은 글씨 부분)을 바꾸지 마세요.", ""]
    for i, w in enumerate(plan["weeks"]):
        L.append(f"## {w['name']} · {w['label']} ({w['range']})")
        ms = f"{w['m']} " if w.get("m") else ""
        L.append(f"이정표 {ms}{md_long(parse_date(w['mDate']))}: {w['goal']}")
        L.append("")
        for t in plan["tasks"]:
            if t["week"] != i:
                continue
            L.append(f"- [ ] <b>{md_long(parse_date(t['date']))} {t['title']}</b>")
            if nonempty(t.get("detail")):
                L.append(f"  - {t['detail']}")
            L.append(f"  - 끝 기준: {t['doneBy']}")
        L.append("")
    L.append("## 개발일지")
    L.append("")
    return "\n".join(L)


def capabilities(plan):
    cap = {"db": {}, "sample": {}}
    n = plan.get("notion")
    if n:
        cap["mcp"] = {"servers": [{"server": n.get("server") or "Notion", "tools": ["notion-fetch", "notion-update-page"]}]}
    return cap


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan")
    ap.add_argument("--check", action="store_true", help="검증만 하고 아무것도 쓰지 않는다")
    ap.add_argument("--out", help="만들 HTML 경로")
    ap.add_argument("--notion-md", help="노션에 붙일 체크리스트 마크다운 경로")
    ap.add_argument("--standalone", action="store_true",
                    help="브라우저에서 바로 열 수 있게 문서 틀로 감싼다(로컬 미리보기 전용. Artifact로 올릴 파일에는 쓰지 않는다)")
    ap.add_argument("--shift-to", help="계획 전체의 시작일을 이 날짜로 옮긴다(YYYY-MM-DD)")
    a = ap.parse_args()

    try:
        plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"오류: 계획 파일을 읽지 못했습니다: {e}", file=sys.stderr)
        return 1
    errors, warnings = validate(plan)
    for w in warnings:
        print(f"경고: {w}")
    if errors:
        for e in errors:
            print(f"오류: {e}", file=sys.stderr)
        print(f"검증 실패: 오류 {len(errors)}개 — 아무것도 쓰지 않았습니다.", file=sys.stderr)
        return 1
    shift = None
    if a.shift_to:
        shift = parse_date(a.shift_to)
        if not shift:
            print("오류: --shift-to는 YYYY-MM-DD 형식이어야 합니다.", file=sys.stderr)
            return 1
    norm, notes = normalize(plan, shift)
    for n in dict.fromkeys(notes):
        print(f"참고: {n}")
    if shift:
        if shift.weekday() != parse_date(plan["start"]).weekday():
            print(f"경고: --shift-to 날짜({md_long(shift)})의 요일이 원래 시작일({md_long(parse_date(plan['start']))})과 달라 작업이 주말에 걸릴 수 있습니다.")
        e2, w2 = validate(norm)
        if e2:
            for e in e2:
                print(f"오류(날짜 이동 후): {e}", file=sys.stderr)
            return 1
        for w in w2:
            if w not in warnings:
                print(f"경고(날짜 이동 후): {w}")
    print(f"검증 통과: 주 {len(norm['weeks'])}개, 작업 {len(norm['tasks'])}개, 기간 {norm['start']} ~ {norm['end']}")
    if a.check:
        return 0
    if not a.out and not a.notion_md:
        print("오류: --out 또는 --notion-md 중 하나는 필요합니다(검증만 하려면 --check).", file=sys.stderr)
        return 1
    if a.out:
        out_html = render_html(norm)
        if a.standalone:
            out_html = STANDALONE_HEAD + out_html + "</body></html>\n"
        Path(a.out).write_text(out_html, encoding="utf-8")
        print(f"HTML: {a.out}")
    if a.notion_md:
        Path(a.notion_md).write_text(render_notion(norm), encoding="utf-8")
        print(f"노션 마크다운: {a.notion_md}")
    print("capabilities: " + json.dumps(capabilities(norm), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
