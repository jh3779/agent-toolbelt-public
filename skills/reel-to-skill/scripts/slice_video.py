#!/usr/bin/env python3
"""녹화 영상을 장면 단위 슬라이스로 나누고 구간별 대표 프레임을 뽑는다.

    python3 slice_video.py <영상파일> [--out DIR] [--threshold 0.3]
                           [--min-slice 1.0] [--max-slice 2.5] [--max-slices 80]

표준 라이브러리 + ffmpeg/ffprobe 만 쓴다(추가 설치 없음).
결과: <out>/slices.json + <out>/frames/sNNN_a.jpg(구간 시작 직후), sNNN_b.jpg(구간 중간)

슬라이스 규칙
  1. ffmpeg scene 점수가 --threshold 를 넘는 시점을 컷으로 본다.
  2. 직전 경계와 --min-slice 초 이내의 컷은 버린다(깜빡임 방지).
  3. --max-slice 초(기본 2.5)보다 긴 구간은 균등 분할한다. 화면 녹화처럼 컷이 거의
     감지되지 않는 영상에서는 사실상 이 촘촘한 간격이 슬라이스 기준이 된다.
  4. 전체가 --max-slices 개를 넘으면 중단한다(토큰 폭주 방지 — 임계값을 올려 다시 실행).
"""
import argparse
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

FRAME_WIDTH = 720  # 모델이 읽기 좋고 토큰도 아끼는 폭


def die(msg):
    print(f"오류: {msg}", file=sys.stderr)
    sys.exit(1)


def run(cmd):
    """셸을 거치지 않고 실행한다(경로에 공백·특수문자가 있어도 안전)."""
    return subprocess.run(cmd, capture_output=True, text=True)


def probe(video):
    r = run(["ffprobe", "-v", "error", "-print_format", "json",
             "-show_format", "-show_streams", str(video)])
    if r.returncode != 0:
        die(f"ffprobe 실패(영상 파일이 아닐 수 있음): {r.stderr.strip()[:200]}")
    info = json.loads(r.stdout)
    vstreams = [s for s in info.get("streams", []) if s.get("codec_type") == "video"]
    if not vstreams:
        die("영상 스트림이 없습니다.")
    duration = float(info.get("format", {}).get("duration") or vstreams[0].get("duration") or 0)
    if duration <= 0:
        die("영상 길이를 읽지 못했습니다.")
    return {
        "duration": round(duration, 3),
        "width": vstreams[0].get("width"),
        "height": vstreams[0].get("height"),
        "has_audio": any(s.get("codec_type") == "audio" for s in info["streams"]),
    }


def detect_cuts(video, threshold):
    """scene 점수가 threshold 를 넘는 프레임의 시각(초) 목록."""
    r = run(["ffmpeg", "-nostats", "-hide_banner", "-i", str(video), "-an",
             "-vf", f"select='gt(scene,{threshold})',metadata=print:file=-",
             "-f", "null", "-"])
    if r.returncode != 0:
        die(f"장면 감지 실패: {r.stderr.strip()[-200:]}")
    return sorted(float(m) for m in re.findall(r"pts_time:([0-9.]+)", r.stdout))


def build_boundaries(cuts, duration, min_slice, max_slice):
    bounds = [0.0]
    for t in cuts:
        if t - bounds[-1] >= min_slice and duration - t >= min_slice:
            bounds.append(t)
    bounds.append(duration)

    out = [bounds[0]]
    for start, end in zip(bounds, bounds[1:]):
        length = end - start
        parts = max(1, math.ceil(length / max_slice))
        for i in range(1, parts):
            out.append(start + length * i / parts)
        out.append(end)
    return [round(b, 3) for b in out]


def extract_frame(video, t, dest):
    r = run(["ffmpeg", "-nostats", "-hide_banner", "-loglevel", "error", "-y",
             "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1",
             "-vf", f"scale='min({FRAME_WIDTH},iw)':-2", "-q:v", "3", str(dest)])
    return r.returncode == 0 and dest.exists()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--out", help="출력 폴더(기본: ./reel-work/<영상이름>)")
    ap.add_argument("--threshold", type=float, default=0.3)
    ap.add_argument("--min-slice", type=float, default=1.0)
    ap.add_argument("--max-slice", type=float, default=2.5)
    ap.add_argument("--max-slices", type=int, default=80)
    args = ap.parse_args()

    video = Path(args.video).expanduser()
    if not video.is_file():
        die(f"파일이 없습니다: {video}")
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            die(f"{tool} 이(가) 설치돼 있지 않습니다.")
    if args.min_slice <= 0 or args.max_slice < args.min_slice:
        die("--min-slice 는 0보다 크고 --max-slice 이하여야 합니다.")

    out = Path(args.out).expanduser() if args.out else Path("reel-work") / video.stem
    frames_dir = out / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    meta = probe(video)
    cuts = detect_cuts(video, args.threshold)
    bounds = build_boundaries(cuts, meta["duration"], args.min_slice, args.max_slice)
    count = len(bounds) - 1
    if count > args.max_slices:
        die(f"슬라이스 {count}개 > 상한 {args.max_slices}개. --threshold 를 올리거나 "
            f"--max-slice 를 늘려 다시 실행하세요.")

    slices, failed = [], []
    for i, (start, end) in enumerate(zip(bounds, bounds[1:]), start=1):
        length = end - start
        last = meta["duration"] - 0.05
        times = {"a": min(start + min(0.15, length / 4), last), "b": min(start + length / 2, last)}
        frames = []
        for tag, t in times.items():
            name = f"s{i:03d}_{tag}.jpg"
            if extract_frame(video, max(t, 0.0), frames_dir / name):
                frames.append(f"frames/{name}")
            else:
                failed.append(name)
        slices.append({
            "id": f"s{i:03d}",
            "start": start,
            "end": end,
            "duration": round(length, 3),
            "frames": frames,
        })

    result = {
        "source": str(video.resolve()),
        "video": meta,
        "params": {k: getattr(args, k.replace("-", "_")) for k in
                   ("threshold", "min-slice", "max-slice", "max-slices")},
        "detected_cuts": len(cuts),
        "slices": slices,
    }
    (out / "slices.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"슬라이스 {count}개 (감지된 컷 {len(cuts)}개, 길이 {meta['duration']}s)")
    print(f"결과: {out / 'slices.json'}")
    if failed:
        print(f"경고: 프레임 추출 실패 {len(failed)}개: {', '.join(failed[:5])}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
