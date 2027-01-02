#!/usr/bin/env python3
"""Render a track: piano via sfizz, optional low pad, then mix.

Pad engines:
  sine  - pure low sine drone synthesized from the pad MIDI (default)
  gm    - GM warm pad via FluidSynth + MuseScore, low-passed
The pad is mixed at `pad_db` below the piano's peak level.
"""
import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import render  # noqa: E402
import synth_pad  # noqa: E402

MUSE = "/usr/share/sounds/sf2/MuseScore_General_Full.sf2"
IR_PATH = Path(__file__).resolve().parent.parent / ".cache" / "ir_hall.wav"


def _ensure_ir():
    if IR_PATH.exists():
        return IR_PATH
    sr, dur = 44100, 1.4
    n = int(dur * sr)
    t = np.arange(n) / sr
    rng = np.random.default_rng(7)
    env = np.exp(-t / 0.25)
    base = rng.normal(0, 1, n) * env
    for delay, gain in [(0.011, 0.6), (0.019, 0.45), (0.027, 0.3), (0.041, 0.2)]:
        base[int(delay * sr)] += gain
    L = base
    R = np.roll(base, 37) * 0.98 + rng.normal(0, 0.01, n) * env
    L /= np.sqrt(np.sum(L ** 2))
    R /= np.sqrt(np.sum(R ** 2))
    IR_PATH.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(IR_PATH), np.stack([L, R], axis=1), sr)
    return IR_PATH


def _reverb(wav, wet=0.12):
    from scipy.signal import fftconvolve
    wav = Path(wav)
    y, sr = sf.read(str(wav), always_2d=True)
    ir, isr = sf.read(str(_ensure_ir()), always_2d=True)
    if isr != sr:
        return wav
    out = np.zeros_like(y)
    for c in range(y.shape[1]):
        w = fftconvolve(y[:, c], ir[:, c])[:len(y)]
        out[:, c] = y[:, c] * (1 - wet) + w * wet
    peak = float(np.max(np.abs(out)))
    if peak > 0.98:
        out *= 0.98 / peak
    sf.write(str(wav), out, sr)
    return wav


def _mix(piano, pad, out, factor, lowpass=None):
    chain = ""
    if lowpass:
        chain += f"lowpass=f={lowpass},"
    chain += f"volume={factor:.6f}"
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(piano), "-i", str(pad),
        "-filter_complex",
        f"[1:a]{chain}[p];[0:a][p]amix=inputs=2:duration=longest:normalize=0",
        "-ac", "2", "-ar", "44100", str(out),
    ]
    subprocess.run(cmd, check=True)


def render_track(midi, out, pad_midi=None, pad_db=-18.0, pad_engine="sine",
                 reverb_wet=0.06):
    midi = Path(midi)
    out = Path(out)
    piano = out.with_name(out.stem + ".piano.wav")
    render.render(midi, out_wav=piano, engine="sfizz")
    if pad_midi:
        pad = out.with_name(out.stem + ".pad.wav")
        if pad_engine == "sine":
            dur = sf.info(str(piano)).duration
            synth_pad.synth(pad_midi, pad, dur)
            y, _ = sf.read(str(piano), always_2d=True)
            peak = float(np.max(np.abs(y)))
            factor = (peak * 10 ** (pad_db / 20.0)) / 0.9
            _mix(piano, pad, out, factor, lowpass=None)
        else:
            render.render(pad_midi, out_wav=pad, engine="fluidsynth", soundfont=MUSE)
            factor = 10 ** (pad_db / 20.0)
            _mix(piano, pad, out, factor, lowpass=300)
        piano.unlink(missing_ok=True)
        pad.unlink(missing_ok=True)
        print(f"[track] {out}  (piano + {pad_engine} pad {pad_db}dB)")
    else:
        piano.replace(out)
        print(f"[track] {out}  (piano only)")
    if reverb_wet > 0:
        _reverb(out, reverb_wet)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("midi")
    ap.add_argument("--pad-midi", default=None)
    ap.add_argument("--pad-db", type=float, default=-18.0)
    ap.add_argument("--pad-engine", choices=["sine", "gm"], default="sine")
    ap.add_argument("--reverb-wet", type=float, default=0.06)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    render_track(args.midi, args.out, args.pad_midi, args.pad_db,
                 args.pad_engine, args.reverb_wet)


if __name__ == "__main__":
    main()
