#!/usr/bin/env python3
"""Procedural baby-sleep piano MIDI generator.

Each preset maps a text prompt to musical parameters (tempo, key,
progression, register, articulation).  The piece is generated so that the
last chord resolves back into the first, making it seamless-loopable.
"""
import argparse
import random
from pathlib import Path

from midiutil import MIDIFile

ROOT = Path(__file__).resolve().parent.parent
MIDI_DIR = ROOT / "midi"

SCALES = {
    "major": [0, 2, 4, 5, 7, 9, 11],
    "minor": [0, 2, 3, 5, 7, 8, 10],
}

# Progression degrees are 0-based scale indices (0 = tonic).
#   i-VI-III-VII minor = [0, 5, 2, 6]
#   I-V-vi-IV major    = [0, 4, 5, 3]
PRESETS = {
    "lullaby_felt": dict(
        tempo=55, root=57, scale="minor",
        progression=[0, 5, 2, 6], bars_per_chord=2, cycles=16,
        pattern="block_melody", melody_low=7, melody_high=13,
        vel_low=45, vel_high=66, humanize_ms=18, reverb=0.85,
    ),
    "musicbox": dict(
        tempo=58, root=60, scale="major",
        progression=[0, 4, 5, 3], bars_per_chord=2, cycles=16,
        pattern="arpeggio", melody_low=8, melody_high=14,
        vel_low=50, vel_high=72, humanize_ms=12, reverb=0.75,
    ),
    "minimal_sparse": dict(
        tempo=50, root=62, scale="minor",
        progression=[0, 5], bars_per_chord=4, cycles=16,
        pattern="sparse", melody_low=7, melody_high=12,
        vel_low=40, vel_high=58, humanize_ms=25, reverb=0.9,
    ),
    "piano_strings": dict(
        tempo=60, root=53, scale="major",
        progression=[0, 5, 3, 4], bars_per_chord=2, cycles=16,
        pattern="block_melody", melody_low=7, melody_high=14,
        vel_low=48, vel_high=70, humanize_ms=15, reverb=0.8,
    ),
}

BEATS_PER_BAR = 4


def degree_pitch(root, scale, degree, octave=0):
    """Pitch for a (possibly negative / >6) scale degree."""
    idx = degree % 7
    octs = degree // 7 + octave
    return root + SCALES[scale][idx] + 12 * octs


def chord_pitches(root, scale, degree, octave=0):
    return [degree_pitch(root, scale, degree + k, octave) for k in (0, 2, 4)]


def add_note(midi, track, channel, pitch, start, dur, vel, rng, humanize):
    jitter = rng.uniform(-humanize, humanize)
    t = max(0.0, start + jitter)
    v = int(max(1, min(127, vel + rng.randint(-4, 4))))
    midi.addNote(track, channel, int(pitch), t, max(0.1, dur), v)


def generate(preset, seed=1, out_dir=None):
    if preset not in PRESETS:
        raise KeyError(f"unknown preset {preset!r}; choose from {list(PRESETS)}")
    p = PRESETS[preset]
    rng = random.Random(seed)

    tempo = p["tempo"]
    root = p["root"]
    scale = p["scale"]
    prog = p["progression"]
    bpc = p["bars_per_chord"]
    cycles = p["cycles"]
    pattern = p["pattern"]
    vel_low, vel_high = p["vel_low"], p["vel_high"]
    humanize = p["humanize_ms"] / 1000.0 / (tempo / 60.0)  # beats

    beats_per_chord = bpc * BEATS_PER_BAR
    total_chords = len(prog) * cycles

    midi = MIDIFile(1)
    track, channel = 0, 0
    midi.addTempo(track, 0, tempo)
    midi.addProgramChange(track, channel, 0, 0)  # Acoustic Grand Piano

    melody_deg = rng.randint(p["melody_low"], p["melody_high"])

    for ci in range(total_chords):
        deg = prog[ci % len(prog)]
        start = ci * beats_per_chord
        bass = degree_pitch(root, scale, deg, -1)
        chord = chord_pitches(root, scale, deg, 0)

        add_note(midi, track, channel, bass, start,
                 beats_per_chord * 0.98, rng.randint(vel_low, vel_high), rng, humanize)

        if pattern == "block_melody":
            for bar in range(bpc):
                bs = start + bar * BEATS_PER_BAR
                for pitch in chord:
                    add_note(midi, track, channel, pitch, bs,
                             BEATS_PER_BAR * 0.98,
                             rng.randint(vel_low, vel_high), rng, humanize)
        elif pattern == "arpeggio":
            seq = chord + [chord[0] + 12]
            step = beats_per_chord / len(seq)
            for i, pitch in enumerate(seq):
                add_note(midi, track, channel, pitch, start + i * step,
                         step * 1.6, rng.randint(vel_low, vel_high - 4), rng, humanize)
        elif pattern == "sparse":
            add_note(midi, track, channel, chord[0], start,
                     beats_per_chord * 0.8, rng.randint(vel_low, vel_high - 6), rng, humanize)
            add_note(midi, track, channel, chord[2], start + beats_per_chord * 0.5,
                     beats_per_chord * 0.45, rng.randint(vel_low, vel_high - 10), rng, humanize)

        # melody
        nnotes = {"block_melody": 2, "arpeggio": 3, "sparse": 1}[pattern]
        for k in range(nnotes):
            melody_deg = min(p["melody_high"],
                             max(p["melody_low"], melody_deg + rng.choice([-2, -1, 0, 0, 1, 2])))
            pitch = degree_pitch(root, scale, melody_deg, 0)
            if pitch > 100:
                pitch -= 12
            mt = start + k * beats_per_chord / nnotes + rng.uniform(0.0, 0.15)
            add_note(midi, track, channel, pitch, mt,
                     beats_per_chord / nnotes * 1.25,
                     rng.randint(vel_low - 6, vel_high - 10), rng, humanize)

    out_dir = Path(out_dir) if out_dir else MIDI_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{preset}_{seed:02d}.mid"
    with open(out_path, "wb") as fh:
        midi.writeFile(fh)

    total_beats = total_chords * beats_per_chord
    seconds = total_beats * 60.0 / tempo
    print(f"[compose] {out_path}  ({total_chords} chords, {seconds / 60:.1f} min)")
    return out_path


def main():
    ap = argparse.ArgumentParser(description="Generate baby-sleep piano MIDI")
    ap.add_argument("--preset", default="lullaby_felt", choices=list(PRESETS))
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--list", action="store_true", help="list presets")
    args = ap.parse_args()
    if args.list:
        for name, p in PRESETS.items():
            print(f"{name:16s} tempo={p['tempo']} key={p['scale']:5s} "
                  f"pattern={p['pattern']}")
        return
    generate(args.preset, args.seed, args.out_dir)


if __name__ == "__main__":
    main()
