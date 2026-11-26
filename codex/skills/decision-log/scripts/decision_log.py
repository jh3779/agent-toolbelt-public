#!/usr/bin/env python3
"""결정 기록 도구 — ADR(docs/adr/NNNN-slug.md)과 DEC(.agent/DECISIONS.md)를 만들고, 상태·대체를 표시하고, 정합성을 검사한다.

    decision_log.py check      [--root DIR] [--adr-dir docs/adr] [--dec-file .agent/DECISIONS.md] [--json] [--all]
    decision_log.py new-adr    "제목" --slug my-slug [--status Proposed] [--date YYYY-MM-DD] [--dry-run]
    decision_log.py new-dec    "제목" [--status Accepted] [--date YYYY-MM-DD] [--create] [--dry-run]
    decision_log.py set-status adr|dec N STATUS [--date YYYY-MM-DD] [--dry-run]
    decision_log.py supersede  adr|dec OLD NEW [--dry-run]

표준 라이브러리만 쓴다. 번호 매기기·상태·대체 표시·검사 같은 기계적인 일만 한다. 본문(맥락·이유·대안)은 사람이나
에이전트가 쓴다. 기존 형식을 읽고 맞추며, 어떤 명령도 git·커밋을 건드리지 않는다.
"""
import argparse
import datetime as dt
import difflib
import json
import os
import re
import sys
from pathlib import Path

ADR_FILE_RE = re.compile(r"^(\d{4})-([a-z0-9][a-z0-9-]*)\.md$")
ADR_HEAD_RE = re.compile(r"^#\s+(?:ADR-)?(\d{4})[.:]\s*(.+?)\s*$")
ADR_STATUS_RE = re.compile(r"^-\s*Status:\s*(.*?)\s*$", re.M)
ADR_SUPERSEDES_RE = re.compile(r"^-\s*Supersedes:\s*(.*?)\s*$", re.M)
DEC_HEAD_RE = re.compile(r"^## DEC-(\d+):\s*(.*?)\s*$")
DEC_ANYHEAD_RE = re.compile(r"^## DEC-")
FIELD_RE = re.compile(r"^- \*\*([A-Za-z]+)\*\*:[ \t]*(.*?)[ \t]*$")
STATUS_WORDS = ("Proposed", "Accepted", "Deprecated", "Rejected", "Superseded")
SETTABLE = ("Proposed", "Accepted", "Deprecated", "Rejected")
DEC_FIELDS = ("Decision", "Reason", "Alternatives", "Status", "Date")
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
PLACEHOLDER_RE = re.compile(r"^<[^<>\n]{2,}>$", re.M)
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)


def die(msg, code=1):
    print(f"오류: {msg}", file=sys.stderr)
    sys.exit(code)


def today():
    return dt.date.today().isoformat()


def valid_date(s):
    try:
        return bool(DATE_RE.fullmatch(s)) and dt.date.fromisoformat(s) is not None
    except ValueError:
        return False


def read(p):
    return Path(p).read_text(encoding="utf-8", errors="replace")


def write_atomic(path, text, dry, label=None):
    path = Path(path)
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    if dry:
        diff = "".join(difflib.unified_diff(old.splitlines(True), text.splitlines(True),
                                            fromfile=f"a/{path.name}", tofile=f"b/{path.name}", n=1))
        print(f"[dry-run] {label or path}")
        print(diff or "(변경 없음)")
        return
    tmp = path.with_name(path.name + ".tmp-decision-log")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def status_word(s):
    m = re.match(r"\s*([A-Za-z]+)", s or "")
    return m.group(1) if m else ""


# ------------------------------------------------------------------ 읽기
def load_adrs(adr_dir):
    """[{n, path, name, title, status_raw, word, date, superseded_by[], supersedes[], text, head_n}]"""
    out = []
    if not adr_dir.is_dir():
        return out
    for p in sorted(adr_dir.glob("*.md")):
        m = ADR_FILE_RE.match(p.name)
        if not m:
            continue
        text = read(p)
        head = next((l for l in text.splitlines() if l.strip()), "")
        hm = ADR_HEAD_RE.match(head)
        top = "\n".join(text.splitlines()[:40])
        sm = ADR_STATUS_RE.search(top)
        sraw = sm.group(1) if sm else None
        sup_by = [int(x) for x in re.findall(r"Superseded by\s+(?:ADR-)?(\d{4})", sraw or "")]
        spm = ADR_SUPERSEDES_RE.search(top)
        sups = [int(x) for x in re.findall(r"(?:ADR-)?(\d{4})", spm.group(1))] if spm else []
        dm = DATE_RE.search(sraw or "")
        out.append({"n": int(m.group(1)), "path": p, "name": p.name, "title": hm.group(2) if hm else None,
                    "head_n": int(hm.group(1)) if hm else None, "status_raw": sraw, "word": status_word(sraw),
                    "date": dm.group(0) if dm else None, "superseded_by": sup_by, "supersedes": sups, "text": text})
    return out


def split_dec_entries(text):
    """[(start_line_idx, end_line_idx, number, title, lines)] — ## DEC- 제목 줄 기준."""
    lines = text.splitlines()
    idx = [i for i, l in enumerate(lines) if DEC_ANYHEAD_RE.match(l)]
    res = []
    for k, i in enumerate(idx):
        j = idx[k + 1] if k + 1 < len(idx) else len(lines)
        for q in range(i + 1, j):  # 다음 "## " 제목(DEC 아님)에서 끊는다
            if lines[q].startswith("## "):
                j = q
                break
        m = DEC_HEAD_RE.match(lines[i])
        res.append((i, j, int(m.group(1)) if m else None, m.group(2) if m else lines[i], lines[i:j]))
    return res


def parse_dec(text):
    ents = []
    for i, j, n, title, lines in split_dec_entries(text):
        fields = {}
        for l in lines[1:]:
            fm = FIELD_RE.match(l)
            if fm and fm.group(1) not in fields:
                fields[fm.group(1)] = COMMENT_RE.sub("", fm.group(2)).strip()
        st = fields.get("Status", "")
        ents.append({"n": n, "title": title if n is not None else None, "heading": lines[0], "fields": fields,
                     "word": status_word(st), "status_raw": st, "start": i, "end": j,
                     "superseded_by": [int(x) for x in re.findall(r"Superseded by\s+DEC-(\d+)", st)],
                     "supersedes": [int(x) for x in re.findall(r"DEC-(\d+)", fields.get("Supersedes", ""))],
                     "text": "\n".join(lines)})
    return ents


# ------------------------------------------------------------------ 검사
def check(root, adr_dir, dec_file, want_adr=True, want_dec=True):
    E, W = [], []

    def err(code, where, msg):
        E.append({"code": code, "where": where, "msg": msg})

    def warn(code, where, msg):
        W.append({"code": code, "where": where, "msg": msg})

    checked = {"adr": 0, "dec": 0}
    adrs = load_adrs(adr_dir) if want_adr else []
    if adrs:
        checked["adr"] = len(adrs)
        by_n = {}
        for a in adrs:
            by_n.setdefault(a["n"], []).append(a)
        for n, lst in sorted(by_n.items()):
            if len(lst) > 1:
                err("ADR-NUM-DUP", f"ADR {n:04d}", "같은 번호의 파일이 여러 개입니다: " + ", ".join(x["name"] for x in lst))
        nums = sorted(by_n)
        gaps = [n for n in range(nums[0], nums[-1] + 1) if n not in by_n]
        if gaps:
            warn("ADR-GAP", "번호", f"빠진 번호 {len(gaps)}개: " + ", ".join(f"{g:04d}" for g in gaps[:8]) + (" …" if len(gaps) > 8 else ""))
        titles = {}
        for a in adrs:
            where = a["name"]
            if a["head_n"] is None:
                err("ADR-NO-HEADER", where, "첫 줄이 '# NNNN. 제목' 또는 '# ADR-NNNN: 제목' 형식이 아닙니다.")
            elif a["head_n"] != a["n"]:
                err("ADR-FILE-HEADER", where, f"파일명 번호({a['n']:04d})와 제목 번호({a['head_n']:04d})가 다릅니다.")
            if a["status_raw"] is None:
                err("ADR-NO-STATUS", where, "'- Status:' 줄이 없습니다(앞 40줄 안).")
            else:
                if a["word"] not in STATUS_WORDS:
                    warn("ADR-STATUS-VOCAB", where, f"알 수 없는 상태값: {a['status_raw'][:40]!r}")
                if a["word"] == "Accepted" and not a["date"]:
                    warn("ADR-NO-DATE", where, "Accepted인데 상태 줄에 날짜가 없습니다.")
                if a["word"] == "Superseded" and not a["superseded_by"]:
                    warn("ADR-SUPERSEDED-NOREF", where, "Superseded인데 어느 ADR이 대체했는지(Superseded by NNNN)가 없습니다.")
                if a["word"] == "Accepted" and PLACEHOLDER_RE.search(a["text"]):
                    warn("ADR-PLACEHOLDER", where, "Accepted인데 채우지 않은 <자리표시> 줄이 남아 있습니다.")
            for t in a["superseded_by"]:
                tgt = by_n.get(t)
                if not tgt:
                    err("ADR-SUPERSEDED-TARGET", where, f"Superseded by {t:04d}인데 해당 ADR이 없습니다.")
                elif a["n"] not in tgt[0]["supersedes"] and not re.search(rf"ADR-0*{a['n']}(?!\d)", tgt[0]["text"]):
                    warn("ADR-SUPERSEDES-REVERSE", where, f"{t:04d}에 '- Supersedes: ADR-{a['n']:04d}' 줄이 없습니다(양방향 표기).")
            for o in a["supersedes"]:
                old = by_n.get(o)
                if not old:
                    err("ADR-SUPERSEDES-TARGET", where, f"Supersedes ADR-{o:04d}인데 해당 ADR이 없습니다.")
                elif a["n"] not in old[0]["superseded_by"]:
                    warn("ADR-SUPERSEDES-STATUS", where, f"ADR-{o:04d}의 상태가 'Superseded by {a['n']:04d}'가 아닙니다.")
            for m in re.finditer(r"`(docs/adr/(\d{4})-[^`\s]+\.md)`", a["text"]):
                if not (root / m.group(1)).exists():
                    err("ADR-REF-PATH", where, f"인용한 ADR 경로가 없습니다: {m.group(1)}")
            for t in sorted({int(x) for x in re.findall(r"ADR-(\d{4})", a["text"])}):
                if t not in by_n:
                    warn("ADR-REF-NUM", where, f"ADR-{t:04d}를 언급하지만 그 번호의 파일이 없습니다.")
            if a["title"]:
                titles.setdefault(re.sub(r"\W+", "", a["title"]).lower(), []).append(a["name"])
        for k, v in titles.items():
            if len(v) > 1:
                warn("DUP-TITLE", "ADR", "제목이 같은 ADR: " + ", ".join(v))

    decs = []
    if want_dec and dec_file.is_file():
        decs = parse_dec(read(dec_file))
    if decs:
        checked["dec"] = len(decs)
        adr_nums = {a["n"] for a in adrs} if want_adr else None
        by_n = {}
        for d in decs:
            if d["n"] is None:
                err("DEC-HEADING", dec_file.name, f"제목 형식이 '## DEC-NNN: 제목'이 아닙니다: {d['heading'][:50]!r}")
                continue
            by_n.setdefault(d["n"], []).append(d)
        for n, lst in sorted(by_n.items()):
            if len(lst) > 1:
                err("DEC-NUM-DUP", f"DEC-{n:03d}", f"같은 번호의 항목이 {len(lst)}개입니다.")
        nums = sorted(by_n)
        if nums:
            gaps = [n for n in range(nums[0], nums[-1] + 1) if n not in by_n]
            if gaps:
                warn("DEC-GAP", "번호", f"빠진 번호 {len(gaps)}개: " + ", ".join(f"{g:03d}" for g in gaps[:8]) + (" …" if len(gaps) > 8 else ""))
            seq = [d["n"] for d in decs if d["n"] is not None]
            if seq != sorted(seq):
                warn("DEC-ORDER", "순서", "파일 안 항목 순서가 번호 오름차순이 아닙니다.")
        missing = {f: [] for f in DEC_FIELDS}
        for d in decs:
            if d["n"] is None:
                continue
            where = f"DEC-{d['n']:03d}"
            for f in DEC_FIELDS:
                if not d["fields"].get(f):
                    missing[f].append(where)
            if d["fields"].get("Status") and d["word"] not in STATUS_WORDS:
                warn("DEC-STATUS-VOCAB", where, f"알 수 없는 상태값: {d['status_raw'][:40]!r}")
            if d["fields"].get("Date") and not DATE_RE.search(d["fields"]["Date"]):
                warn("DEC-DATE-FORMAT", where, f"Date에 YYYY-MM-DD가 없습니다: {d['fields']['Date'][:30]!r}")
            for t in d["superseded_by"]:
                if t not in by_n:
                    err("DEC-SUPERSEDED-TARGET", where, f"Superseded by DEC-{t:03d}인데 해당 항목이 없습니다.")
                elif d["n"] not in by_n[t][0]["supersedes"] and not re.search(rf"DEC-0*{d['n']}(?!\d)", by_n[t][0]["text"]):
                    warn("DEC-SUPERSEDES-REVERSE", where, f"DEC-{t:03d}에 '- **Supersedes**: DEC-{d['n']:03d}' 줄이 없습니다(양방향 표기).")
            for o in d["supersedes"]:
                if o not in by_n:
                    err("DEC-SUPERSEDES-TARGET", where, f"Supersedes DEC-{o:03d}인데 해당 항목이 없습니다.")
                elif d["n"] not in by_n[o][0]["superseded_by"]:
                    warn("DEC-SUPERSEDES-STATUS", where, f"DEC-{o:03d}의 상태가 'Superseded by DEC-{d['n']:03d}'가 아닙니다.")
            for m in re.finditer(r"`(docs/adr/(\d{4})-[^`\s]+\.md)`", d["text"]):
                if not (root / m.group(1)).exists():
                    err("DEC-REF-ADR-PATH", where, f"인용한 ADR 경로가 없습니다: {m.group(1)}")
            if adr_nums is not None:
                for t in sorted({int(x) for x in re.findall(r"ADR-(\d{4})", d["text"])}):
                    if t not in adr_nums:
                        warn("DEC-REF-ADR-NUM", where, f"ADR-{t:04d}를 언급하지만 그 번호의 파일이 없습니다.")
        for f, lst in missing.items():
            if lst:
                warn("DEC-FIELD", f"**{f}**", f"비어 있거나 없는 항목 {len(lst)}개: " + ", ".join(lst[:6]) + (" …" if len(lst) > 6 else ""))
        titles = {}
        for d in decs:
            if d["title"]:
                titles.setdefault(re.sub(r"\W+", "", d["title"]).lower(), []).append(f"DEC-{d['n']:03d}")
        for v in titles.values():
            if len(v) > 1:
                warn("DUP-TITLE", "DEC", "제목이 같은 항목: " + ", ".join(v))
    return E, W, checked


def cmd_check(a):
    root = Path(a.root).resolve()
    adr_dir, dec_file = root / a.adr_dir, root / a.dec_file
    E, W, checked = check(root, adr_dir, dec_file, not a.no_adr, not a.no_dec)
    if checked["adr"] == 0 and checked["dec"] == 0:
        print(f"검사할 기록이 없습니다: {adr_dir} (ADR), {dec_file} (DEC)", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps({"checked": checked, "errors": E, "warnings": W}, ensure_ascii=False, indent=1))
        return 1 if E else 0
    print(f"검사 대상: ADR {checked['adr']}개, DEC {checked['dec']}개")
    for title, items in (("오류", E), ("경고", W)):
        if not items:
            continue
        print(f"\n{title} {len(items)}개")
        seen = {}
        for it in items:
            seen[it["code"]] = seen.get(it["code"], 0) + 1
            if a.all or seen[it["code"]] <= 5:
                print(f"  [{it['code']}] {it['where']}: {it['msg']}")
            elif seen[it["code"]] == 6:
                print(f"  [{it['code']}] … 더 있음(--all로 모두 보기)")
    if not E and not W:
        print("문제 없음")
    return 1 if E else 0


# ------------------------------------------------------------------ 만들기
def slugify(title):
    s = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return s[:60].strip("-")


ADR_TEMPLATE = """# {n:04d}. {title}

- Status: {status}{date}
- 결정 주체: <누가 결정했나>
- 관련: <관련 ADR·문서·이슈>

## 맥락

<이 결정을 하게 만든 상황과 제약>

## 결정

<무엇으로 정했나 — 한두 문장으로 먼저>

## 드라이버

<결정을 좌우한 요인>

## 검토한 대안

<고려했지만 기각한 대안과 기각 이유>

## 결과

<이 결정으로 달라지는 것, 감수하는 위험>
"""


def cmd_new_adr(a):
    root = Path(a.root).resolve()
    adr_dir = root / a.adr_dir
    if not adr_dir.is_dir():
        die(f"ADR 폴더가 없습니다: {adr_dir} (--adr-dir로 지정하거나 먼저 폴더를 만드세요)")
    if a.status not in SETTABLE:
        die(f"--status는 {', '.join(SETTABLE)} 중 하나여야 합니다.")
    if not valid_date(a.date):
        die("--date는 YYYY-MM-DD 형식이어야 합니다.")
    slug = a.slug or slugify(a.title)
    if not slug or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
        die("파일 이름(slug)을 정할 수 없습니다. 영문 소문자·숫자·-로 된 --slug를 주세요.")
    adrs = load_adrs(adr_dir)
    n = (max([x["n"] for x in adrs]) + 1) if adrs else 1
    path = adr_dir / f"{n:04d}-{slug}.md"
    if path.exists():
        die(f"이미 있는 파일입니다: {path}")
    date_part = f" ({a.date})" if a.status == "Accepted" else ""
    write_atomic(path, ADR_TEMPLATE.format(n=n, title=a.title.strip(), status=a.status, date=date_part), a.dry_run, str(path))
    if not a.dry_run:
        print(path)
    return 0


def cmd_new_dec(a):
    root = Path(a.root).resolve()
    f = root / a.dec_file
    if a.status not in SETTABLE:
        die(f"--status는 {', '.join(SETTABLE)} 중 하나여야 합니다.")
    if not valid_date(a.date):
        die("--date는 YYYY-MM-DD 형식이어야 합니다.")
    if not f.is_file():
        if not a.create:
            die(f"결정 파일이 없습니다: {f} (handoff init으로 만들거나 --create로 최소 파일을 만드세요)")
        text = "# Decisions\n"
    else:
        text = read(f)
    nums = [d["n"] for d in parse_dec(text) if d["n"] is not None]
    n = (max(nums) + 1) if nums else 1
    width = max(3, len(str(n)))
    entry = (f"## DEC-{n:0{width}d}: {a.title.strip()}\n- **Decision**:\n- **Reason**:\n- **Alternatives**:\n"
             f"- **Status**: {a.status}\n- **Date**: {a.date}\n")
    if not text.strip():
        new_text = text + entry
    else:  # 앞 항목과 빈 줄 하나만 띄운다(원래 끝의 빈 줄은 건드리지 않는다)
        tail = len(text) - len(text.rstrip("\n"))
        new_text = text + "\n" * max(0, 2 - tail) + entry
    write_atomic(f, new_text, a.dry_run, str(f))
    if not a.dry_run:
        print(f"DEC-{n:0{width}d}")
    return 0


# ------------------------------------------------------------------ 상태·대체
def adr_by_num(root, adr_dir, n):
    for x in load_adrs(root / adr_dir):
        if x["n"] == n:
            return x
    die(f"ADR {n:04d}를 찾지 못했습니다.")


def replace_adr_status(text, new_line):
    top = text.splitlines(True)
    for i, l in enumerate(top[:40]):
        if ADR_STATUS_RE.match(l.rstrip("\n")):
            top[i] = new_line + ("\n" if l.endswith("\n") else "")
            return "".join(top), i
    die("'- Status:' 줄을 찾지 못했습니다.")


def add_supersedes_adr(text, old_n):
    lines = text.splitlines(True)
    for i, l in enumerate(lines[:40]):
        if ADR_SUPERSEDES_RE.match(l.rstrip("\n")):
            if f"{old_n:04d}" in l:
                return text
            lines[i] = l.rstrip("\n") + f", ADR-{old_n:04d}" + ("\n" if l.endswith("\n") else "")
            return "".join(lines)
    for i, l in enumerate(lines[:40]):
        if ADR_STATUS_RE.match(l.rstrip("\n")):
            lines.insert(i + 1, f"- Supersedes: ADR-{old_n:04d}\n")
            return "".join(lines)
    die("새 ADR에서 '- Status:' 줄을 찾지 못해 Supersedes 줄을 넣을 수 없습니다.")


def dec_entry_span(text, n):
    for i, j, num, title, lines in split_dec_entries(text):
        if num == n:
            return i, j
    die(f"DEC-{n}을(를) 찾지 못했습니다.")


def set_dec_field(text, n, field, value, after=None):
    lines = text.splitlines(True)
    i, j = dec_entry_span(text, n)
    for q in range(i + 1, j):
        fm = FIELD_RE.match(lines[q].rstrip("\n"))
        if fm and fm.group(1) == field:
            lines[q] = f"- **{field}**: {value}\n"
            return "".join(lines)
    # 없으면 after 필드 뒤(없으면 항목 끝)에 넣는다
    ins = j
    while ins > i + 1 and not lines[ins - 1].strip():
        ins -= 1
    if after:
        for q in range(i + 1, j):
            fm = FIELD_RE.match(lines[q].rstrip("\n"))
            if fm and fm.group(1) == after:
                ins = q + 1
                break
    lines.insert(ins, f"- **{field}**: {value}\n")
    return "".join(lines)


def cmd_set_status(a):
    root = Path(a.root).resolve()
    if a.status not in SETTABLE:
        die(f"STATUS는 {', '.join(SETTABLE)} 중 하나여야 합니다(대체는 supersede 명령).")
    if not valid_date(a.date):
        die("--date는 YYYY-MM-DD 형식이어야 합니다.")
    if a.kind == "adr":
        x = adr_by_num(root, a.adr_dir, a.n)
        new_line = f"- Status: {a.status}" + (f" ({a.date})" if a.status == "Accepted" else "")
        text, _ = replace_adr_status(x["text"], new_line)
        write_atomic(x["path"], text, a.dry_run)
    else:
        f = root / a.dec_file
        if not f.is_file():
            die(f"결정 파일이 없습니다: {f}")
        text = set_dec_field(read(f), a.n, "Status", a.status, after="Alternatives")
        write_atomic(f, text, a.dry_run)
    if not a.dry_run:
        print(f"{a.kind.upper()} {a.n} → {a.status}")
    return 0


def cmd_supersede(a):
    root = Path(a.root).resolve()
    if a.old == a.new:
        die("OLD와 NEW가 같습니다.")
    if a.kind == "adr":
        old, new = adr_by_num(root, a.adr_dir, a.old), adr_by_num(root, a.adr_dir, a.new)
        if old["word"] == "Superseded":
            die(f"ADR {a.old:04d}는 이미 Superseded 상태입니다({old['status_raw']}).")
        old_text, _ = replace_adr_status(old["text"], f"- Status: Superseded by {a.new:04d}")
        new_text = add_supersedes_adr(new["text"], a.old)
        write_atomic(old["path"], old_text, a.dry_run)
        write_atomic(new["path"], new_text, a.dry_run)
    else:
        f = root / a.dec_file
        if not f.is_file():
            die(f"결정 파일이 없습니다: {f}")
        text = read(f)
        ents = {d["n"]: d for d in parse_dec(text) if d["n"] is not None}
        if a.old not in ents or a.new not in ents:
            die("OLD와 NEW 모두 존재하는 DEC 번호여야 합니다.")
        if ents[a.old]["word"] == "Superseded":
            die(f"DEC-{a.old}는 이미 Superseded 상태입니다({ents[a.old]['status_raw']}).")
        width = max(3, len(str(max(ents))))
        text = set_dec_field(text, a.old, "Status", f"Superseded by DEC-{a.new:0{width}d}", after="Alternatives")
        prev = ents[a.new]["fields"].get("Supersedes", "")
        if f"DEC-{a.old:0{width}d}" not in prev:
            val = (prev + ", " if prev else "") + f"DEC-{a.old:0{width}d}"
            text = set_dec_field(text, a.new, "Supersedes", val, after="Status")
        write_atomic(f, text, a.dry_run)
    if not a.dry_run:
        print(f"{a.kind.upper()} {a.old} ← 대체: {a.new}")
    return 0


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p, adr=True, dec=True):
        p.add_argument("--root", default=".", help="프로젝트 루트(기본: 현재 폴더)")
        if adr:
            p.add_argument("--adr-dir", default="docs/adr")
        if dec:
            p.add_argument("--dec-file", default=".agent/DECISIONS.md")
        p.add_argument("--dry-run", action="store_true", help="쓰지 않고 바뀔 내용만 보여 준다") if p.prog.split()[-1] != "check" else None

    p = sub.add_parser("check")
    common(p)
    p.add_argument("--json", action="store_true")
    p.add_argument("--all", action="store_true", help="같은 종류의 항목도 모두 보여 준다")
    p.add_argument("--no-adr", action="store_true")
    p.add_argument("--no-dec", action="store_true")
    p.set_defaults(fn=cmd_check)

    p = sub.add_parser("new-adr")
    common(p, dec=False)
    p.add_argument("title")
    p.add_argument("--slug")
    p.add_argument("--status", default="Proposed")
    p.add_argument("--date", default=today())
    p.set_defaults(fn=cmd_new_adr)

    p = sub.add_parser("new-dec")
    common(p, adr=False)
    p.add_argument("title")
    p.add_argument("--status", default="Accepted")
    p.add_argument("--date", default=today())
    p.add_argument("--create", action="store_true", help="결정 파일이 없으면 최소 파일을 만든다")
    p.set_defaults(fn=cmd_new_dec)

    p = sub.add_parser("set-status")
    common(p)
    p.add_argument("kind", choices=("adr", "dec"))
    p.add_argument("n", type=int)
    p.add_argument("status")
    p.add_argument("--date", default=today())
    p.set_defaults(fn=cmd_set_status)

    p = sub.add_parser("supersede")
    common(p)
    p.add_argument("kind", choices=("adr", "dec"))
    p.add_argument("old", type=int)
    p.add_argument("new", type=int)
    p.set_defaults(fn=cmd_supersede)

    a = ap.parse_args()
    if not hasattr(a, "dry_run"):
        a.dry_run = False
    sys.exit(a.fn(a))


if __name__ == "__main__":
    main()
