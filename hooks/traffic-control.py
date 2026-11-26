#!/usr/bin/env python3
"""traffic-control — SessionStart 훅: 현재 프로젝트의 .agent/ 문서를 읽어 세션 시작 컨텍스트로 주입한다.

- 읽기 전용(git 은 GIT_OPTIONAL_LOCKS=0·fsmonitor 끔). 파일을 수정하지 않고, 실패해도 세션을 막지 않는다(항상 exit 0).
- .agent/가 없으면 아무것도 출력하지 않는다.
- 주입 내용: HANDOFF(목표·phase·다음 작업·미해결) + PROJECT_CONTEXT(제약·권한) 발췌
  + 실제 git 상태(문서와 대조용) + 문서-실제 불일치 경고(HEAD 해시 대조, 검토일 경과).
- 길이 상한(MAX_TOTAL)에 걸려도 [경고·git 상태·행동 지침]은 항상 남긴다: 이 셋을 먼저 확보하고,
  남은 예산을 긴 섹션들에 나눠 주며 잘린 곳에는 표시(…(생략))를 붙인다.
"""
import datetime
import json
import os
import re
import subprocess
import sys

MAX_TOTAL = 6000
MAX_SECTION = 1200
SECTION_LIMITS = {"Agent Permissions": 2400, "Constraints": 1800}  # 사고를 막는 안전장치 섹션은 더 넉넉히
STALE_DAYS = 30
GIT_TIMEOUT = 3

GUIDE = (
    "## 행동 지침\n"
    "- 위 Constraints·Agent Permissions를 벗어나는 작업은 하기 전에 사용자에게 먼저 확인한다.\n"
    "- 사용자 요청이 Current Objective와 무관하면, 진행 전에 '목표 변경인지 별도 작업인지' 한 줄로 확인한다.\n"
    "- HANDOFF의 서술과 위 git 상태가 어긋나면 조용히 넘어가지 말고 먼저 알린다.\n"
    "- 상세는 .agent/ 문서를 필요한 부분만 읽는다(전체 로드 금지)."
)


def find_agent_dir(start):
    d = os.path.abspath(start)
    for _ in range(6):
        cand = os.path.join(d, ".agent")
        if os.path.isfile(os.path.join(cand, "PROJECT_CONTEXT.md")) or os.path.isfile(
            os.path.join(cand, "HANDOFF.md")
        ):
            return cand
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    return None


def read_text(path):
    # BOM·잘못된 바이트가 있어도 주입 전체가 사라지지 않도록 utf-8-sig + 대체 문자로 읽는다.
    try:
        with open(path, encoding="utf-8-sig", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


HEADING_RE = re.compile(r"^##\s*\**\s*(?:\d+[.)]\s*)?(.+?)\s*\**\s*$")


def sections(path):
    """'## 제목' 단위로 나눈다. 코드 펜스 안의 ##는 제목이 아니고, 같은 제목이 또 나오면 합쳐서 보존한다.
    제목 앞의 번호('## 1. Current State')와 굵게 표시(**)는 무시한다."""
    text = read_text(path)
    out, name, buf, fence = {}, None, [], False

    def flush():
        if name:
            body = "\n".join(buf).strip()
            out[name] = (out[name] + "\n\n" + body) if name in out else body

    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
        m = None if fence else HEADING_RE.match(line)
        if m:
            flush()
            name, buf = m.group(1).strip(), []
        elif name:
            buf.append(line)
    flush()
    return out


def pick(secs, keys):
    """(제목, 본문) — 본문은 자르지 않은 원문. 자르기는 예산 배분 단계에서 한다."""
    for k, v in secs.items():
        if any(k.startswith(x) for x in keys) and v:
            v = re.sub(r"<!--.*?-->", "", v, flags=re.S).strip()
            if v:
                return k, v
    return None


def fit(text, limit):
    return text if len(text) <= limit else text[:limit].rstrip() + " …(생략)"


def git(cwd, *args):
    """git 출력(strip) 또는 실패 시 None. 실패와 '출력 없음'을 구분한다. 읽기 전용으로 실행한다."""
    env = {**os.environ, "GIT_OPTIONAL_LOCKS": "0"}
    try:
        p = subprocess.run(["git", "-C", cwd, "-c", "core.fsmonitor=false", *args], capture_output=True, text=True, timeout=GIT_TIMEOUT, env=env)
    except Exception:
        return None
    return p.stdout.strip() if p.returncode == 0 else None


# HANDOFF에 해시를 적는 흔한 형식: "HEAD `abc1234`", "HEAD: abc1234", "**HEAD** abc1234", "커밋 `abc1234`",
# "master = `abc1234`", "main(abc1234)". 7~40자 소문자 16진수이고 숫자가 하나는 있어야 한다.
HASH = r"((?=[0-9a-f]*[0-9])[0-9a-f]{7,40})\b"
HEAD_PATTERN = re.compile(r"HEAD[\s*:：=`'\"(]*" + HASH)
OTHER_PATTERNS = (
    re.compile(r"(?:커밋|commit|master|main)[^\n`(]{0,12}[`(]\s*" + HASH),
    re.compile(r"(?:master|main)\s*[`]?\s*=\s*`" + HASH),
)
DATE_PATTERNS = (
    re.compile(r"마지막\s*(?:검토|갱신)일?\**\s*[:：]\s*(\d{4})[-./](\d{1,2})[-./](\d{1,2})"),
    re.compile(r"마지막\s*(?:검토|갱신)일?\**\s*[:：]\s*(\d{4})년\s*(\d{1,2})월\s*(\d{1,2})일"),
    re.compile(r"(?i)last\s+(?:reviewed|updated)\**\s*[:：]\s*(\d{4})[-./](\d{1,2})[-./](\d{1,2})"),
)
REVIEW_TAIL = 1500


def claimed_hash(root, state):
    """HANDOFF Current State 가 '현재 HEAD'로 적은 해시. 명시적으로 HEAD 라고 적은 것을 우선한다.
    숫자만으로 된 값(날짜 20261029 등)은 실제 커밋이 아니면 해시로 보지 않는다."""
    def valid(h):
        return not h.isdigit() or git(root, "cat-file", "-e", f"{h}^{{commit}}") is not None
    for pat in (HEAD_PATTERN, *OTHER_PATTERNS):
        for h in pat.findall(state):
            if valid(h):
                return h
    return None


def head_warning(root, handoff):
    """HANDOFF Current State의 해시와 실제 HEAD를 대조한다. 경고 문자열 목록."""
    state = next((v for k, v in handoff.items() if k.startswith("Current State")), "")
    if not state:
        return []
    real = git(root, "rev-parse", "--verify", "-q", "HEAD")
    if not real:
        return []  # git 저장소가 아니거나 커밋이 없다 — 대조할 대상 자체가 없다
    h = claimed_hash(root, state)
    if not h:
        return ["HEAD 해시 점검 안 됨(Current State에서 해시 미인식) — 'HEAD abc1234'처럼 적으면 자동 대조된다. "
                "경고가 없다고 문서가 최신이라는 뜻은 아니다"]
    if real.startswith(h):
        return []
    if git(root, "cat-file", "-e", f"{h}^{{commit}}") is None:
        return [f"HANDOFF Current State의 해시 `{h}`가 이 저장소에 없다 — 문서가 낡았거나 다른 저장소의 해시일 수 있다"
                + (" (얕은 clone이면 이력이 잘려 있을 수 있다)" if git(root, "rev-parse", "--is-shallow-repository") == "true" else "")]
    # .agent/만 바꾼 커밋은 세지 않는다(체크포인트 커밋 직후의 구조적 오경고 방지)
    n = git(root, "rev-list", "--count", f"{h}..HEAD", "--", ".", ":(exclude).agent")
    if n == "0":
        return []
    return [f"HANDOFF Current State의 HEAD `{h}` 이후 `.agent/` 외 변경 커밋이 {n if n else '?'}개 있다 "
            f"(실제 HEAD `{real[:7]}`) — 문서 서술을 그대로 믿지 말 것"]


def review_warning(agent):
    path = os.path.join(agent, "PROJECT_CONTEXT.md")
    if not os.path.isfile(path):
        return []
    text = read_text(path)
    found = []
    for pat in DATE_PATTERNS:
        found += [(m.start(), m.groups()) for m in pat.finditer(text[-REVIEW_TAIL:])]  # 푸터 근처만 — 본문 속 예시 문장 오인 방지
    if not found:
        return ["PROJECT_CONTEXT 마지막 검토일 점검 안 됨(날짜를 인식하지 못함) — '마지막 검토: YYYY-MM-DD'처럼 푸터에 적으면 자동 점검된다"]
    y, m, d = (int(x) for x in max(found)[1])
    try:
        age = (datetime.date.today() - datetime.date(y, m, d)).days
    except ValueError:
        return [f"PROJECT_CONTEXT 마지막 검토일({y}-{m}-{d})이 올바른 날짜가 아니라 점검하지 못했다"]
    if age > STALE_DAYS:
        return [f"PROJECT_CONTEXT 마지막 검토일 {y:04d}-{m:02d}-{d:02d}로부터 {age}일 경과(기준 {STALE_DAYS}일) "
                "— Tech Stack·방향 등이 낡았을 수 있으니 갱신 필요 여부를 사용자에게 알릴 것"]
    return []


def drift_warnings(agent, root, handoff):
    """.agent/ 문서의 서술이 실제 상태와 어긋났는지 점검한다. 점검 하나가 실패해도 나머지는 계속한다."""
    out = []
    for name, fn in (("HEAD 대조", lambda: head_warning(root, handoff)), ("검토일", lambda: review_warning(agent))):
        try:
            out += fn()
        except Exception as e:
            out.append(f"드리프트 점검({name}) 실패: {type(e).__name__}")
    return out


def build_message(agent, root):
    handoff = sections(os.path.join(agent, "HANDOFF.md"))
    ctx = sections(os.path.join(agent, "PROJECT_CONTEXT.md"))

    # 1) 항상 남길 것: 헤더, 경고, 실제 git 상태, 행동 지침
    fixed = [f"[.agent 자동 로드] 프로젝트: {root}"]
    warnings = drift_warnings(agent, root, handoff)
    if warnings:
        fixed.append("## ⚠️ 문서-실제 불일치 경고\n" + "\n".join(f"- {w}" for w in warnings))
    branch = git(root, "branch", "--show-current")
    dirty = git(root, "status", "--porcelain")
    if dirty is None:
        git_line = "git 상태 조회 실패 또는 git 저장소 아님 — 변경 파일 수를 알 수 없다"
    else:
        n = len(dirty.splitlines())
        git_line = f"브랜치: {branch or '(없음/분리 HEAD)'} · 변경 항목 {n}개(미추적 폴더는 1개로 센다)"
    fixed.append(f"## 실제 git 상태\n{git_line}")

    # 2) 남은 예산을 섹션들에 나눈다. 모자라면 뒤쪽 섹션부터 작게 자르고 항상 '…(생략)'을 표시한다.
    wanted = []
    for secs, keys in ((handoff, ["Current Objective"]), (handoff, ["Current Phase"]), (handoff, ["Next Action"]),
                       (handoff, ["Open Issues"]), (ctx, ["Constraints"]), (ctx, ["Agent Permissions"])):
        got = pick(secs, keys)
        if got:
            wanted.append((got[0], got[1], SECTION_LIMITS.get(got[0], MAX_SECTION)))
    budget = MAX_TOTAL - len("\n\n".join(fixed)) - len(GUIDE) - 4 - 40 * len(wanted)
    parts = []
    for i, (title, body, limit) in enumerate(wanted):
        remaining = len(wanted) - i
        share = max(200, budget // remaining)  # 최소 200자는 보장
        cap = min(limit, share)
        piece = fit(body, cap)
        budget -= len(piece)
        parts.append(f"## {title}\n{piece}")

    ordered = fixed[:1] + fixed[1:-1] + parts + fixed[-1:]  # 헤더, 경고, 섹션들, git 상태(문서와 바로 대조되도록 뒤쪽)
    return "\n\n".join(ordered) + "\n\n" + GUIDE


def main():
    try:
        raw = sys.stdin.buffer.read().decode("utf-8", "surrogateescape")
        data = json.loads(raw) if raw.strip() else {}
    except Exception:
        data = {}
    cwd = data.get("cwd") or os.getcwd()
    agent = find_agent_dir(cwd)
    if not agent:
        return
    msg = build_message(agent, os.path.dirname(agent))
    out = json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": msg}}, ensure_ascii=True)  # 로캘과 무관하게 안전
    sys.stdout.write(out + "\n")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
