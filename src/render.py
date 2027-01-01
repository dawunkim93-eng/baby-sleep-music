#!/usr/bin/env python3
"""Render a MIDI file to WAV.

Default engine is sfizz + the Salamander Grand Piano SFZ (clean acoustic
grand). Falls back to FluidSynth with a SoundFont if sfizz is unavailable.
"""
import argparse
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WAV_DIR = ROOT / "wav"
SF_DIR = ROOT / "soundfonts"
SFIZZ_BIN = ROOT / "tools" / "sfizz_render"
SALAMANDER = Path.home() / "sfz" / "SalamanderGrandPiano-master" / "Salamander Grand Piano V3.sfz"

FALLBACK_SF = [
    "/usr/share/sounds/sf2/MuseScore_General_Full.sf2",
    "/usr/share/sounds/sf2/FluidR3_GM.sf2",
    "/usr/share/sounds/sf2/TimGM6mb.sf2",
]


def find_soundfont(explicit=None):
    if explicit:
        p = Path(explicit)
        if not p.exists():
            raise FileNotFoundError(p)
        return p
    if SF_DIR.exists():
        sf2 = sorted(SF_DIR.glob("*.sf2"))
        if sf2:
            return sf2[0]
    for cand in FALLBACK_SF:
        if Path(cand).exists():
            return Path(cand)
    raise FileNotFoundError("no .sf2 SoundFont found")


def available_engine():
    if SFIZZ_BIN.exists() and SALAMANDER.exists():
        return "sfizz"
    return "fluidsynth"


def _render_sfizz(midi_path, out, sfz, samplerate):
    cmd = [
        str(SFIZZ_BIN), "--use-eot",
        "--sfz", str(sfz), "--midi", str(midi_path), "--wav", str(out),
        "--samplerate", str(samplerate), "-q", "3",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"sfizz_render failed: {res.stderr[-500:]}")


def _render_fluidsynth(midi_path, out, sf, gain, reverb):
    cmd = [
        "fluidsynth", "-ni", "-g", str(gain), "-r", "44100", "-F", str(out),
        "-o", "synth.reverb.active=1",
        "-o", f"synth.reverb.room-size={reverb}",
        "-o", "synth.reverb.damp=0.4",
        "-o", "synth.reverb.width=0.7",
        "-o", "synth.reverb.level=0.8",
        "-o", "synth.chorus.active=0",
        str(sf), str(midi_path),
    ]
    subprocess.run(cmd, check=True)


def render(midi_path, out_wav=None, soundfont=None, gain=1.5, reverb=0.6,
           engine="auto", sfz=None, samplerate=44100):
    midi_path = Path(midi_path)
    if not midi_path.exists():
        raise FileNotFoundError(midi_path)
    out = Path(out_wav) if out_wav else WAV_DIR / f"{midi_path.stem}.wav"
    out.parent.mkdir(parents=True, exist_ok=True)

    if engine == "auto":
        engine = available_engine()

    if engine == "sfizz":
        sfz_path = Path(sfz) if sfz else SALAMANDER
        if not sfz_path.exists():
            raise FileNotFoundError(sfz_path)
        _render_sfizz(midi_path, out, sfz_path, samplerate)
        print(f"[render] {out}  (sfizz/Salamander)")
    else:
        sf = find_soundfont(soundfont)
        _render_fluidsynth(midi_path, out, sf, gain, reverb)
        print(f"[render] {out}  (fluidsynth/{sf.name})")
    return out


def main():
    ap = argparse.ArgumentParser(description="Render MIDI to WAV")
    ap.add_argument("midi")
    ap.add_argument("--out", default=None)
    ap.add_argument("--engine", choices=["auto", "sfizz", "fluidsynth"], default="auto")
    ap.add_argument("--soundfont", default=None)
    ap.add_argument("--gain", type=float, default=1.5)
    ap.add_argument("--samplerate", type=int, default=44100)
    args = ap.parse_args()
    render(args.midi, args.out, soundfont=args.soundfont, gain=args.gain,
           engine=args.engine, samplerate=args.samplerate)


if __name__ == "__main__":
    main()
