#!/usr/bin/env python3
"""One-command pipeline: MIDI -> WAV -> cover -> 1-hour MP4."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import compose
import cover
import make_video
import render
import validate

ROOT = Path(__file__).resolve().parent.parent
IDENTITY = "lullabymoon"


def run(preset, seed, minutes=60, skip_video=False):
    slug = f"{preset}_{seed:02d}"

    midi = compose.generate(preset, seed)
    errs = validate.check_config(preset) + validate.check_midi(midi)
    if errs:
        raise SystemExit("[batch] mood validation failed:\n  " + "\n  ".join(errs))
    print("[validate] mood guidelines OK")

    wav = render.render(midi, reverb=compose.PRESETS[preset]["reverb"])
    img = cover.make_cover(ROOT / "images" / f"{slug}.png", IDENTITY)
    if skip_video:
        return wav, img, None
    video = make_video.make_video(
        wav, img, ROOT / "output" / f"{slug}_{minutes}min.mp4", minutes=minutes)
    return wav, img, video


def main():
    ap = argparse.ArgumentParser(description="Batch generate baby-sleep videos")
    ap.add_argument("--preset", default="lullaby_felt", choices=list(compose.PRESETS))
    ap.add_argument("--count", type=int, default=1)
    ap.add_argument("--seed-start", type=int, default=1)
    ap.add_argument("--minutes", type=int, default=60)
    ap.add_argument("--skip-video", action="store_true")
    args = ap.parse_args()

    for i in range(args.count):
        seed = args.seed_start + i
        print(f"\n=== {args.preset} seed={seed} ===")
        run(args.preset, seed, args.minutes, args.skip_video)


if __name__ == "__main__":
    main()
