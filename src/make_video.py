#!/usr/bin/env python3
"""Build a long sleep video from audio plus one or two still images.

If `second_image` is given the video shows `image_path` for the first
`switch_seconds`, then cuts (with a short fade) to `second_image` for the
rest. A short still-image segment is encoded once (cached) and looped, so long
durations stay reasonably fast.
"""
import argparse
import hashlib
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "output"
CACHE_DIR = ROOT / ".cache"
VF = ("scale=1920:1080:force_original_aspect_ratio=increase,"
      "crop=1920:1080,format=yuv420p")


def _segment(image_path, seg_len, fps, vf):
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    key = hashlib.md5(f"{image_path.resolve()}:{seg_len}:{fps}:{vf}".encode()).hexdigest()[:10]
    seg = CACHE_DIR / f"seg_{key}.mp4"
    if seg.exists():
        return seg
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-loop", "1", "-framerate", str(fps), "-i", str(image_path),
        "-t", str(seg_len), "-vf", vf,
        "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage",
        "-an", str(seg),
    ]
    subprocess.run(cmd, check=True)
    return seg


def make_video(wav_path, image_path, out_path=None, minutes=60, fps=5, fade=5,
               second_image=None, switch_seconds=300, tone="soft"):
    wav_path = Path(wav_path)
    image_path = Path(image_path)
    for p in (wav_path, image_path):
        if not p.exists():
            raise FileNotFoundError(p)
    duration = minutes * 60
    out = Path(out_path) if out_path else OUT_DIR / f"{wav_path.stem}_{minutes}min.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)

    tones = {
        "soft": ("highpass=f=30,treble=g=-5:f=3000,lowpass=f=9000,",
                 "loudnorm=I=-18:TP=-1.5:LRA=9"),
        "bright": ("highpass=f=40,treble=g=2:f=6000,",
                   "loudnorm=I=-16:TP=-1.5:LRA=11"),
        "dull1": ("highpass=f=30,highshelf=g=-8:f=2000,lowpass=f=5500,",
                  "loudnorm=I=-18:TP=-1.5:LRA=9"),
        "dull2": ("highpass=f=30,lowpass=f=4800,acrusher=bits=12:mode=log:aa=1:mix=1,",
                  "loudnorm=I=-18:TP=-1.5:LRA=9"),
        "dull3": ("highpass=f=30,highshelf=g=-10:f=1500,lowpass=f=3500,",
                  "loudnorm=I=-18:TP=-1.5:LRA=9"),
        "reference": ("highpass=f=30,lowshelf=g=4:f=200,lowpass=f=3000,"
                      "stereotools=slev=0.6,",
                      "loudnorm=I=-14.5:TP=-1.0:LRA=7"),
    }
    eq, lufs = tones.get(tone, tones["soft"])
    af = (
        eq
        + f"afade=t=in:st=0:d={fade},"
        + f"afade=t=out:st={duration - fade}:d={fade},"
        + lufs
    )

    if second_image:
        second_image = Path(second_image)
        if not second_image.exists():
            raise FileNotFoundError(second_image)
        sw = min(switch_seconds, duration - 1)
        rem = duration - sw
        seg_a = _segment(image_path, min(sw, 60), fps, VF)
        seg_b = _segment(second_image, min(rem, 60), fps, VF)
        vgraph = (
            f"[0:v]trim=0:{sw},setpts=PTS-STARTPTS,"
            f"fade=t=out:st={max(0, sw - 1)}:d=1[v0];"
            f"[1:v]trim=0:{rem},setpts=PTS-STARTPTS,"
            f"fade=t=in:st=0:d=1[v1];"
            f"[v0][v1]concat=n=2:v=1:a=0[v]"
        )
        fc = f"{vgraph};[2:a]{af}[a]"
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
            "-stream_loop", "-1", "-i", str(seg_a),
            "-stream_loop", "-1", "-i", str(seg_b),
            "-stream_loop", "-1", "-i", str(wav_path),
            "-filter_complex", fc,
            "-map", "[v]", "-map", "[a]",
            "-t", str(duration),
            "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage",
            "-r", str(fps), "-c:a", "aac", "-b:a", "192k",
            str(out),
        ]
        print(f"[video] {duration//60} min (theme 0-{sw}s, then black) -> {out}")
    else:
        seg = _segment(image_path, min(duration, 60), fps, VF)
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
            "-stream_loop", "-1", "-i", str(seg),
            "-stream_loop", "-1", "-i", str(wav_path),
            "-t", str(duration),
            "-map", "0:v", "-map", "1:a",
            "-c:v", "copy", "-af", af,
            "-c:a", "aac", "-b:a", "192k",
            "-shortest", str(out),
        ]
        print(f"[video] {duration//60} min -> {out}")

    subprocess.run(cmd, check=True)
    print(f"[video] done: {out}")
    return out


def main():
    ap = argparse.ArgumentParser(description="Make a sleep video")
    ap.add_argument("wav")
    ap.add_argument("image")
    ap.add_argument("--out", default=None)
    ap.add_argument("--minutes", type=int, default=60)
    ap.add_argument("--fps", type=int, default=5)
    ap.add_argument("--second-image", default=None)
    ap.add_argument("--switch-seconds", type=int, default=300)
    ap.add_argument("--tone",
                    choices=["soft", "bright", "dull1", "dull2", "dull3", "reference"],
                    default="soft")
    args = ap.parse_args()
    make_video(args.wav, args.image, args.out, args.minutes, args.fps,
               second_image=args.second_image, switch_seconds=args.switch_seconds,
               tone=args.tone)


if __name__ == "__main__":
    main()
