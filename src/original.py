#!/usr/bin/env python3
"""Generate original lullabies from the 8-bar template (I I V I / IV I V I),
inspired by the style of the bundled public-domain lullabies."""
import argparse
import random
from pathlib import Path

import abclib
import arrange
import chords as chordlib

ROOT = Path(__file__).resolve().parent.parent
MIDI_DIR = ROOT / "midi"

TEMPLATE_CHORDS = ["C", "C", "G7", "C", "F", "C", "G7", "C"]
SCALE_PCS = [0, 2, 4, 5, 7, 9, 11]

RHYTHMS = [
    [(0.0, 1.0), (1.0, 1.0), (2.0, 1.0)],
    [(0.0, 2.0), (2.0, 1.0)],
    [(0.0, 1.5), (1.5, 1.5)],
    [(0.0, 1.0), (1.0, 0.5), (1.5, 0.5), (2.0, 1.0)],
]

BAR = 3.0


def _scale_pitches():
    return [p for p in range(69, 88) if p % 12 in SCALE_PCS]


def generate(seed=1, name=None, tempo=66, reps=2):
    rng = random.Random(seed)
    name = name or f"original_{seed:02d}"
    rhythm = rng.choice(RHYTHMS)
    pool = _scale_pitches()

    notes = []
    prev = rng.choice([72, 76, 79])
    for b, sym in enumerate(TEMPLATE_CHORDS):
        tones = chordlib.chord_pitches(sym, 72)
        for pos, dur in rhythm:
            if pos == 0 or pos == 2.0:      # strong beats -> chord tone
                pitch = min(tones, key=lambda p: abs(p - prev))
            else:                            # weak beats -> stepwise scale
                target = prev + rng.choice([-2, -1, 1, 2])
                pitch = min(pool, key=lambda p: (abs(p - target), abs(p - prev)))
            while pitch > 86:
                pitch -= 12
            while pitch < 69:
                pitch += 12
            notes.append((b * BAR + pos, dur, pitch))
            prev = pitch

    # resolve the final note to the tonic (C)
    st, dur, _ = notes[-1]
    notes[-1] = (st, dur, 72 if abs(72 - prev) <= abs(84 - prev) else 84)

    tune = abclib.Tune(name=name, meta={"M": "3/4", "quarter_bpm": tempo})
    tune.bar_beats = BAR
    tune.total_beats = BAR * len(TEMPLATE_CHORDS)
    tune.bar_sums = [BAR] * len(TEMPLATE_CHORDS)
    tune.chords = [(i * BAR, sym) for i, sym in enumerate(TEMPLATE_CHORDS)]
    tune.notes = notes

    return arrange.arrange(tune, reps=reps, tempo=tempo, transpose=0,
                           intro=2, outro=2, seed=seed)


def main():
    ap = argparse.ArgumentParser(description="Generate an original template lullaby")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--name", default=None)
    ap.add_argument("--tempo", type=int, default=66)
    ap.add_argument("--reps", type=int, default=2)
    args = ap.parse_args()
    generate(args.seed, args.name, args.tempo, args.reps)


if __name__ == "__main__":
    main()
