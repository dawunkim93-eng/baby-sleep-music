#!/usr/bin/env python3
"""Build a long crossfaded medley WAV from a playlist of rendered tracks."""
import argparse
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "output"


def _duration(path):
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(path)],
        capture_output=True, text=True, check=True)
    return float(res.stdout.strip())


def build_medley(playlist, out_path, minutes=60, xfade=2.0):
    playlist = [Path(p) for p in playlist]
    for p in playlist:
        if not p.exists():
            raise FileNotFoundError(p)
    target = minutes * 60
    seq = []
    total = 0.0
    while total < target + xfade * 2:
        seq.extend(playlist)
        total = sum(_duration(p) for p in seq) - xfade * (len(seq) - 1)

    inputs = []
    for p in seq:
        inputs += ["-i", str(p)]
    parts = []
    prev = "[0]"
    for i in range(1, len(seq)):
        label = f"[a{i}]"
        parts.append(f"{prev}[{i}]acrossfade=d={xfade}:c1=tri:c2=tri{label}")
        prev = label
    parts.append(f"{prev}atrim=0:{target},afade=t=out:st={target - 6}:d=6[out]")
    graph = ";".join(parts)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning", *inputs,
           "-filter_complex", graph, "-map", "[out]",
           "-ar", "44100", "-ac", "2", "-c:a", "pcm_s16le", str(out_path)]
    print(f"[medley] {len(seq)} tracks, ~{total/60:.1f} min -> {out_path}")
    subprocess.run(cmd, check=True)
    print(f"[medley] done: {out_path}")
    return out_path


def main():
    ap = argparse.ArgumentParser(description="Build a crossfaded medley WAV")
    ap.add_argument("tracks", nargs="+")
    ap.add_argument("--out", default=str(OUT_DIR / "medley.wav"))
    ap.add_argument("--minutes", type=int, default=60)
    ap.add_argument("--xfade", type=float, default=2.0)
    args = ap.parse_args()
    build_medley(args.tracks, args.out, args.minutes, args.xfade)


if __name__ == "__main__":
    main()
