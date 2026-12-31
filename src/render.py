#!/usr/bin/env python3
"""Render a MIDI file to WAV using the FluidSynth CLI and a SoundFont."""
import argparse
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WAV_DIR = ROOT / "wav"
SF_DIR = ROOT / "soundfonts"

FALLBACK_SF = [
    "/usr/share/sounds/sf2/TimGM6mb.sf2",
    "/usr/share/sounds/sf2/default-GM.sf2",
    "/usr/share/soundfonts/default.sf2",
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


def render(midi_path, out_wav=None, soundfont=None, gain=3.0, reverb=0.85):
    midi_path = Path(midi_path)
    if not midi_path.exists():
        raise FileNotFoundError(midi_path)
    out = Path(out_wav) if out_wav else WAV_DIR / f"{midi_path.stem}.wav"
    out.parent.mkdir(parents=True, exist_ok=True)
    sf = find_soundfont(soundfont)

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
    print(f"[render] {out}  (soundfont={sf.name})")
    return out


def main():
    ap = argparse.ArgumentParser(description="Render MIDI to WAV with FluidSynth")
    ap.add_argument("midi")
    ap.add_argument("--out", default=None)
    ap.add_argument("--soundfont", default=None)
    ap.add_argument("--gain", type=float, default=3.0)
    args = ap.parse_args()
    render(args.midi, args.out, args.soundfont, args.gain)


if __name__ == "__main__":
    main()
