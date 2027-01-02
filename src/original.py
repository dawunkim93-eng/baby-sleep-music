#!/usr/bin/env python3
"""Generate original lullabies from multiple templates (progression, meter,
key, rhythm) so episodes are diverse rather than near-identical."""
import argparse
import random
from pathlib import Path

import abclib
import arrange
import chords as chordlib
import templates as tpl

ROOT = Path(__file__).resolve().parent.parent
MIDI_DIR = ROOT / "midi"

SCALE_PCS = [0, 2, 4, 5, 7, 9, 11]
MEL_BASE = 60
MEL_LO, MEL_HI = 58, 84


def _scale_pitches():
    return [p for p in range(MEL_LO, MEL_HI + 1) if p % 12 in SCALE_PCS]


def generate(seed=1, name=None, tempo=None, reps=2, template_index=None,
             key_shift=None, pad_out=None, key_offset=0):
    rng = random.Random(seed)
    ti = template_index if template_index is not None else seed
    t = tpl.template(ti)
    name = name or f"original_{t['name']}_{seed:02d}"
    bar = tpl.bar_beats(t["meter"])
    chords_prog = t["progression"]
    rhythm = rng.choice(tpl.RHYTHMS[3 if bar == 3 else 4])
    pool = _scale_pitches()
    tempo = tempo or t["tempo"]
    if key_shift is None:
        key_shift = t["key_shift"]
    key_shift += key_offset

    notes = []
    prev = rng.choice([64, 67, 69])
    for b, sym in enumerate(chords_prog):
        tones = [p for p in chordlib.chord_pitches(sym, MEL_BASE) if MEL_LO <= p <= MEL_HI]
        if not tones:
            tones = chordlib.chord_pitches(sym, MEL_BASE)
        for pos, dur in rhythm:
            if pos in (0.0, 2.0):
                pitch = min(tones, key=lambda p: abs(p - prev))
            else:
                target = prev + rng.choice([-2, -1, 1, 2])
                pitch = min(pool, key=lambda p: (abs(p - target), abs(p - prev)))
            while pitch > MEL_HI:
                pitch -= 12
            while pitch < MEL_LO:
                pitch += 12
            notes.append((b * bar + pos, dur, pitch))
            prev = pitch

    # resolve final note to the tonic C
    st, dur, _ = notes[-1]
    notes[-1] = (st, dur, 60 if abs(60 - prev) <= abs(72 - prev) else 72)

    tune = abclib.Tune(name=name, meta={"M": t["meter"], "quarter_bpm": tempo})
    tune.bar_beats = bar
    tune.total_beats = bar * len(chords_prog)
    tune.bar_sums = [bar] * len(chords_prog)
    tune.chords = [(i * bar, sym) for i, sym in enumerate(chords_prog)]
    tune.notes = notes

    return arrange.arrange(tune, reps=reps, tempo=tempo, transpose=0,
                           intro=2, outro=2, seed=seed, key_shift=key_shift,
                           pad_out=pad_out)


def main():
    ap = argparse.ArgumentParser(description="Generate a diverse original lullaby")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--name", default=None)
    ap.add_argument("--tempo", type=int, default=None)
    ap.add_argument("--reps", type=int, default=2)
    ap.add_argument("--template", type=int, default=None)
    ap.add_argument("--key-shift", type=int, default=None)
    ap.add_argument("--pad-midi", default=None)
    ap.add_argument("--key-offset", type=int, default=0)
    args = ap.parse_args()
    generate(args.seed, args.name, args.tempo, args.reps,
             args.template, args.key_shift, args.pad_midi, args.key_offset)


if __name__ == "__main__":
    main()
