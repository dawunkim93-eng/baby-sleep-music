#!/usr/bin/env python3
"""Render the same excerpt with different SoundFonts for A/B comparison.

Produces short MP3 clips in output/compare/ so the timbre can be auditioned
before committing to a full 60-minute render.
"""
import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import compose  # noqa: E402
import render  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output" / "compare"

FONTS = [
    ("01_timgm6mb", "/usr/share/sounds/sf2/TimGM6mb.sf2"),
    ("02_fluidr3", "/usr/share/sounds/sf2/FluidR3_GM.sf2"),
    ("03_musescore", "/usr/share/sounds/sf2/MuseScore_General_Full.sf2"),
]

LOUDNORM = "loudnorm=I=-16:TP=-1.5:LRA=11"
MASTER = f"highpass=f=55,treble=g=2:f=6000,{LOUDNORM}"


def _clip(wav, out, start, dur, af):
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-ss", str(start), "-t", str(dur), "-i", str(wav),
        "-af", af, "-codec:a", "libmp3lame", "-b:a", "192k", str(out),
    ]
    subprocess.run(cmd, check=True)


def main():
    ap = argparse.ArgumentParser(description="A/B SoundFont comparison clips")
    ap.add_argument("--preset", default="lullaby_felt")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--start", type=float, default=60.0)
    ap.add_argument("--dur", type=float, default=30.0)
    ap.add_argument("--gain", type=float, default=1.5)
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    midi = compose.generate(args.preset, args.seed)
    reverb = compose.PRESETS[args.preset].get("reverb", 0.6)

    produced = []
    for name, sf in FONTS:
        if not Path(sf).exists():
            print(f"[skip] {name}: {sf} not found")
            continue
        raw = OUT / f"raw_{name}.wav"
        render.render(midi, out_wav=raw, soundfont=sf,
                      gain=args.gain, reverb=reverb)

        base = OUT / f"{name}.mp3"
        _clip(raw, base, args.start, args.dur, LOUDNORM)
        produced.append(base)

        if name.startswith("03"):
            master = OUT / "04_musescore_master.mp3"
            _clip(raw, master, args.start, args.dur, MASTER)
            produced.append(master)

        raw.unlink(missing_ok=True)

    print("\n[compare] clips ready in", OUT)
    for p in produced:
        print("  -", p.name)


if __name__ == "__main__":
    main()
