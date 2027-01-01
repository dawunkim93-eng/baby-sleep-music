#!/usr/bin/env python3
"""Procedural baby-sleep piano MIDI generator.

Presets map a text prompt to musical parameters (tempo, key, progression,
register, articulation).  Everything is designed around a warm, cozy mood:
major keys, comfortable mid register, gentle 6/8 rocking, consonant melodies.
The piece is generated so the last chord resolves into the first, making it
seamless-loopable.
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
#   I-V-vi-IV major = [0, 4, 5, 3]
#   I-vi-IV-V major = [0, 5, 3, 4]
PRESETS = {
    "lullaby_felt": dict(
        tempo=64, root=60, scale="major",
        progression=[0, 4, 5, 3], bars_per_chord=2, cycles=24,
        beats_per_bar=3, pattern="rocking",
        vel_low=52, vel_high=72, humanize_ms=15, reverb=0.65,
    ),
    "musicbox": dict(
        tempo=66, root=60, scale="major",
        progression=[0, 4, 5, 3], bars_per_chord=2, cycles=16,
        beats_per_bar=4, pattern="arpeggio",
        vel_low=54, vel_high=74, humanize_ms=12, reverb=0.60,
    ),
    "minimal_sparse": dict(
        tempo=60, root=62, scale="major",
        progression=[0, 4, 5, 3], bars_per_chord=4, cycles=8,
        beats_per_bar=4, pattern="sparse",
        vel_low=45, vel_high=62, humanize_ms=20, reverb=0.65,
    ),
    "piano_strings": dict(
        tempo=64, root=65, scale="major",
        progression=[0, 4, 5, 3], bars_per_chord=2, cycles=24,
        beats_per_bar=3, pattern="rocking",
        vel_low=50, vel_high=70, humanize_ms=14, reverb=0.60,
    ),
    "lullaby_warm": dict(
        tempo=62, root=60, scale="major",
        progression=[0, 5, 3, 4], bars_per_chord=2, cycles=24,
        beats_per_bar=3, pattern="rocking",
        vel_low=50, vel_high=70, humanize_ms=16, reverb=0.70,
    ),
}

# Simple rhythmic motifs per bar length (offset in beats, duration in beats).
MOTIFS = {
    3: [
        [(0.0, 1.0), (1.0, 1.0), (2.0, 1.0)],
        [(0.0, 1.5), (1.5, 1.5)],
        [(0.0, 1.0), (1.5, 0.5), (2.0, 1.0)],
        [(0.0, 2.0), (2.0, 1.0)],
    ],
    4: [
        [(0.0, 1.0), (1.0, 1.0), (2.0, 2.0)],
        [(0.0, 1.5), (2.0, 1.0), (3.0, 1.0)],
        [(0.0, 1.0), (1.5, 0.5), (2.0, 2.0)],
        [(0.0, 2.0), (2.0, 2.0)],
    ],
}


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
    v = int(max(1, min(127, vel + rng.randint(-3, 3))))
    midi.addNote(track, channel, int(pitch), t, max(0.1, dur), v)


def _melody_bar(midi, track, channel, chord, bar_start, bpb, motif, rng,
                vel_low, vel_high, humanize):
    """Consonant melody: a random walk over the chord-tone pool only."""
    pool = [chord[0], chord[1], chord[2], chord[0] + 12]
    idx = rng.randint(0, 3)
    for pos, dur in motif:
        if pos >= bpb:
            continue
        idx = min(3, max(0, idx + rng.choice([-1, -1, 0, 0, 1, 1])))
        pitch = pool[idx] + 12
        if pitch > 100:
            pitch -= 12
        v = rng.randint(vel_low, vel_high)
        add_note(midi, track, channel, pitch, bar_start + pos,
                 min(dur, bpb - pos) * 0.98, v, rng, humanize)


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
    bpb = p["beats_per_bar"]
    pattern = p["pattern"]
    vel_low, vel_high = p["vel_low"], p["vel_high"]
    humanize = p["humanize_ms"] / 1000.0 / (tempo / 60.0)  # beats

    total_bars = bpc * len(prog) * cycles
    midi = MIDIFile(1)
    track, channel = 0, 0
    midi.addTempo(track, 0, tempo)
    if bpb == 3:
        midi.addTimeSignature(track, 0, 6, 3, 24, 8)  # 6/8
    else:
        midi.addTimeSignature(track, 0, 4, 2, 24, 8)  # 4/4
    midi.addProgramChange(track, channel, 0, 0)  # Acoustic Grand Piano

    motifs = MOTIFS[bpb]
    current_motif = rng.choice(motifs)

    for bi in range(total_bars):
        ci = bi // bpc
        deg = prog[ci % len(prog)]
        bar_start = bi * bpb
        chord = chord_pitches(root, scale, deg, 0)
        bass = degree_pitch(root, scale, deg, -1)
        if bi % bpc == 0:
            current_motif = rng.choice(motifs)

        if p.get("pedal", True):
            midi.addControllerEvent(track, channel, bar_start, 64, 0)
            midi.addControllerEvent(track, channel, bar_start + 0.05, 64, 127)
            midi.addControllerEvent(track, channel, bar_start + bpb * 0.96, 64, 0)

        add_note(midi, track, channel, bass, bar_start,
                 bpb * 0.95, rng.randint(vel_low, vel_high), rng, humanize)

        if pattern == "rocking":
            positions = [1.0, 1.5, 2.0, 2.5] if bpb == 3 else [1.0, 1.5, 2.0, 3.0]
            arp = [chord[2], chord[1], chord[0], chord[1]]
            for pos, pitch in zip(positions, arp):
                if pos < bpb:
                    add_note(midi, track, channel, pitch, bar_start + pos,
                             0.7, rng.randint(vel_low, vel_high - 4), rng, humanize)
        elif pattern == "arpeggio":
            seq = chord + [chord[0] + 12]
            step = bpb / len(seq)
            for i, pitch in enumerate(seq):
                add_note(midi, track, channel, pitch, bar_start + i * step,
                         step * 1.5, rng.randint(vel_low, vel_high - 4), rng, humanize)
        elif pattern == "block_melody":
            for pitch in chord:
                add_note(midi, track, channel, pitch, bar_start,
                         bpb * 0.95, rng.randint(vel_low, vel_high), rng, humanize)
        elif pattern == "sparse":
            if bi % 2 == 0:
                add_note(midi, track, channel, chord[0], bar_start + 1.0,
                         bpb * 0.6, rng.randint(vel_low, vel_high - 6), rng, humanize)

        if pattern == "sparse":
            if bi % 2 == 0:
                _melody_bar(midi, track, channel, chord, bar_start, bpb,
                            current_motif[:2], rng, vel_low, vel_high - 8, humanize)
        else:
            _melody_bar(midi, track, channel, chord, bar_start, bpb,
                        current_motif, rng, vel_low, vel_high - 6, humanize)

    out_dir = Path(out_dir) if out_dir else MIDI_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{preset}_{seed:02d}.mid"
    with open(out_path, "wb") as fh:
        midi.writeFile(fh)

    total_beats = total_bars * bpb
    seconds = total_beats * 60.0 / tempo
    print(f"[compose] {out_path}  ({total_bars} bars, {seconds / 60:.1f} min)")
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
