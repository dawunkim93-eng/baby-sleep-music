#!/usr/bin/env python3
"""Render a track: piano via sfizz, optional low warm pad via FluidSynth
(MuseScore General), then mix the pad underneath at a low level."""
import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import render  # noqa: E402

MUSE = "/usr/share/sounds/sf2/MuseScore_General_Full.sf2"


def mix(piano, pad, out, pad_db):
    factor = 10 ** (pad_db / 20.0)
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(piano), "-i", str(pad),
        "-filter_complex",
        f"[1:a]lowpass=f=300,volume={factor:.4f}[p];"
        f"[0:a][p]amix=inputs=2:duration=longest:normalize=0",
        "-ac", "2", "-ar", "44100", str(out),
    ]
    subprocess.run(cmd, check=True)


def render_track(midi, out, pad_midi=None, pad_db=-18.0):
    midi = Path(midi)
    out = Path(out)
    piano = out.with_name(out.stem + ".piano.wav")
    render.render(midi, out_wav=piano, engine="sfizz")
    if pad_midi:
        pad = out.with_name(out.stem + ".pad.wav")
        render.render(pad_midi, out_wav=pad, engine="fluidsynth",
                      soundfont=MUSE)
        mix(piano, pad, out, pad_db)
        piano.unlink(missing_ok=True)
        pad.unlink(missing_ok=True)
        print(f"[track] {out}  (piano + pad {pad_db}dB)")
    else:
        piano.replace(out)
        print(f"[track] {out}  (piano only)")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("midi")
    ap.add_argument("--pad-midi", default=None)
    ap.add_argument("--pad-db", type=float, default=-18.0)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    render_track(args.midi, args.out, args.pad_midi, args.pad_db)


if __name__ == "__main__":
    main()
