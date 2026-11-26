#!/usr/bin/env python3
"""reel-to-skill slice_video.py 회귀 테스트 — 합성 영상(ffmpeg lavfi)으로 임시 폴더에서만 실행한다.

    python3 tests/run_reel_slicer_tests.py     # 실패가 있으면 exit 1
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

SCRIPT = os.path.realpath(os.path.join(
    os.path.dirname(__file__), "..", "skills", "reel-to-skill", "scripts", "slice_video.py"))
BASE = tempfile.mkdtemp(prefix="reelslice-")
PASS = FAIL = 0


def check(name, ok, detail=""):
    global PASS, FAIL
    if ok:
        PASS += 1
    else:
        FAIL += 1
        print(f"  ❌ {name} {detail}")


def make_video(path, colors_secs):
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for c, d in colors_secs:
        cmd += ["-f", "lavfi", "-i", f"color=c={c}:s=320x240:d={d}:r=25"]
    n = len(colors_secs)
    cmd += ["-filter_complex", "".join(f"[{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0",
            "-pix_fmt", "yuv420p", path]
    subprocess.run(cmd, check=True)


def slice_run(*args):
    return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True)


try:
    if not shutil.which("ffmpeg"):
        print("ffmpeg 없음 — 테스트 건너뜀")
        sys.exit(0)

    # 1) 색이 3번 바뀌는 영상 → 컷 2개, 슬라이스 3개, 컷 시각 ≈ 3.0 / 6.5
    v1 = os.path.join(BASE, "three scenes.mp4")  # 공백 포함 경로도 함께 검증
    make_video(v1, [("red", 3), ("blue", 3.5), ("green", 3)])
    out1 = os.path.join(BASE, "out1")
    r = slice_run(v1, "--out", out1, "--max-slice", "10")
    check("3장면: 정상 종료", r.returncode == 0, r.stderr)
    data = json.load(open(os.path.join(out1, "slices.json"), encoding="utf-8"))
    check("3장면: 슬라이스 3개", len(data["slices"]) == 3, str(len(data["slices"])))
    ends = [s["end"] for s in data["slices"]]
    check("3장면: 경계 시각 근사", abs(ends[0] - 3.0) < 0.2 and abs(ends[1] - 6.5) < 0.2, str(ends))
    check("3장면: 프레임 파일 존재",
          all(os.path.isfile(os.path.join(out1, f)) for s in data["slices"] for f in s["frames"]))
    check("3장면: 구간당 프레임 2장", all(len(s["frames"]) == 2 for s in data["slices"]))

    check("3장면: transcript 필드 없음", all("transcript" not in s for s in data["slices"]))

    # 2) 컷 없는 14초 영상 → 기본 max-slice 2.5 로 균등 6분할(ceil(14/2.5))
    v2 = os.path.join(BASE, "flat.mp4")
    make_video(v2, [("gray", 14)])
    out2 = os.path.join(BASE, "out2")
    r = slice_run(v2, "--out", out2)
    check("단색: 정상 종료", r.returncode == 0, r.stderr)
    d2 = json.load(open(os.path.join(out2, "slices.json"), encoding="utf-8"))
    check("단색: 균등 6분할", len(d2["slices"]) == 6, str(len(d2["slices"])))
    check("단색: 슬라이스 길이가 기본 상한 이하", all(s["duration"] <= 2.5 + 0.01 for s in d2["slices"]))
    check("단색: 슬라이스가 빈틈없이 이어짐",
          d2["slices"][0]["start"] == 0 and abs(d2["slices"][-1]["end"] - 14) < 0.2
          and all(a["end"] == b["start"] for a, b in zip(d2["slices"], d2["slices"][1:])))

    # 3) 슬라이스 상한 초과 → 중단(exit 1)
    out3 = os.path.join(BASE, "out3")
    r = slice_run(v2, "--out", out3, "--max-slices", "2")
    check("상한 초과: exit 1", r.returncode == 1, str(r.returncode))

    # 4) 없는 파일 / 영상이 아닌 파일 → exit 1, 트레이스백 없음
    r = slice_run(os.path.join(BASE, "nope.mp4"))
    check("없는 파일: exit 1", r.returncode == 1 and "Traceback" not in r.stderr, r.stderr)
    txt = os.path.join(BASE, "note.txt")
    open(txt, "w").write("not a video")
    r = slice_run(txt, "--out", os.path.join(BASE, "out4"))
    check("영상 아닌 파일: exit 1", r.returncode == 1 and "Traceback" not in r.stderr, r.stderr)

    # 5) 잘못된 파라미터
    r = slice_run(v2, "--out", os.path.join(BASE, "out5"), "--min-slice", "0")
    check("min-slice 0: exit 1", r.returncode == 1, str(r.returncode))
finally:
    shutil.rmtree(BASE, ignore_errors=True)

print(f"\n{PASS} passed, {FAIL} failed")
sys.exit(1 if FAIL else 0)
