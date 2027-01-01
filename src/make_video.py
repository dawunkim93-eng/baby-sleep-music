#!/usr/bin/env python3
"""Build a 1-hour MP4 from a WAV track + a static cover image.

A short still-image segment is encoded once (cached), then the segment and
the audio are both looped to the target length.  Video is stream-copied, so
long durations stay fast.  Audio is faded and loudness-normalised.
"""
import argparse
import hashlib
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "output"
CACHE_DIR = ROOT / ".cache"


def _segment(image_path, seg_len, fps, vf):
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    key = hashlib.md5(f"{image_path.resolve()}:{seg_len}:{fps}:{vf}".encode()).hexdigest()[:10]
    seg = CACHE_DIR / f"seg_{key}.mp4"
    if seg.exists():
        return seg
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-loop", "1", "-framerate", str(fps), "-i", str(image_path),
        "-t", str(seg_len),
        "-vf", vf,
        "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage",
        "-an", str(seg),
    ]
    subprocess.run(cmd, check=True)
    return seg


def make_video(wav_path, image_path, out_path=None, minutes=60, fps=5, fade=5):
    wav_path = Path(wav_path)
    image_path = Path(image_path)
    for p in (wav_path, image_path):
        if not p.exists():
            raise FileNotFoundError(p)
    duration = minutes * 60
    out = Path(out_path) if out_path else OUT_DIR / f"{wav_path.stem}_{minutes}min.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)

    vf = (
        "scale=1920:1080:force_original_aspect_ratio=increase,"
        "crop=1920:1080,format=yuv420p"
    )
    seg_len = min(duration, 60)
    seg = _segment(image_path, seg_len, fps, vf)

    af = (
        "highpass=f=40,treble=g=2:f=6000,"
        f"afade=t=in:st=0:d={fade},"
        f"afade=t=out:st={duration - fade}:d={fade},"
        "loudnorm=I=-16:TP=-1.5:LRA=11"
    )
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        "-stream_loop", "-1", "-i", str(seg),
        "-stream_loop", "-1", "-i", str(wav_path),
        "-t", str(duration),
        "-map", "0:v", "-map", "1:a",
        "-c:v", "copy",
        "-af", af,
        "-c:a", "aac", "-b:a", "192k",
        "-shortest", str(out),
    ]
    print(f"[video] muxing {duration // 60} min -> {out}")
    subprocess.run(cmd, check=True)
    print(f"[video] done: {out}")
    return out


def main():
    ap = argparse.ArgumentParser(description="Make a 1-hour sleep video")
    ap.add_argument("wav")
    ap.add_argument("image")
    ap.add_argument("--out", default=None)
    ap.add_argument("--minutes", type=int, default=60)
    ap.add_argument("--fps", type=int, default=5)
    args = ap.parse_args()
    make_video(args.wav, args.image, args.out, args.minutes, args.fps)


if __name__ == "__main__":
    main()
