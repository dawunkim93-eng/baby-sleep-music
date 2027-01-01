#!/usr/bin/env python3
"""Arrange a parsed ABC lullaby into a piano MIDI: melody from the score plus
a generated accompaniment built from the chord symbols (bass + broken chords,
sustain pedal, dynamics, intro/outro)."""
import argparse
import random
from pathlib import Path

from midiutil import MIDIFile

import abclib
import chords as chordlib

ROOT = Path(__file__).resolve().parent.parent
MIDI_DIR = ROOT / "midi"

# sleep-friendly tempi per tune (quarter-note BPM)
TEMPO = {
    "twinkle": 72, "brahms": 68, "schubert": 60, "flies": 64, "template": 68,
}

CHORD_BASE = 60   # chord tones around C4
BASS_BASE = 48    # bass around C3

# (offset-in-bar, chord-tone index) broken-chord patterns
PATTERNS = {
    4: [(1.0, 0), (1.5, 1), (2.0, 2), (3.0, 1)],
    3: [(1.0, 2), (1.5, 1), (2.0, 0)],
}


def _meter(m):
    try:
        num, den = m.split("/")
        return int(num), int(den)
    except Exception:
        return 4, 4


def _add_note(midi, track, ch, pitch, start, dur, vel, rng, jitter=0.01):
    t = max(0.0, start + rng.uniform(-jitter, jitter))
    v = int(max(1, min(127, vel + rng.randint(-3, 3))))
    midi.addNote(track, ch, int(pitch), t, max(0.1, dur), v)


def _add_accompaniment(midi, track, ch, seg_start, seg_end, symbol,
                       bar_beats, pattern, rng, vel_lo, vel_hi):
    bass = chordlib.bass_pitch(symbol, BASS_BASE)
    tones = chordlib.chord_pitches(symbol, CHORD_BASE)
    _add_note(midi, track, ch, bass, seg_start, seg_end - seg_start,
              rng.randint(vel_lo, vel_hi), rng)

    b = seg_start
    while b < seg_end - 1e-6:
        for off, idx in pattern:
            t = b + off
            if t >= seg_end - 1e-6:
                continue
            pitch = tones[idx % len(tones)]
            _add_note(midi, track, ch, pitch, t, max(0.4, bar_beats * 0.45),
                      rng.randint(vel_lo, vel_hi - 4), rng)
        b += bar_beats


def arrange(tune, reps=2, tempo=None, transpose=12, intro=2, outro=2,
            seed=1, out_path=None):
    rng = random.Random(seed)
    bar = tune.bar_beats
    meter = tune.meta.get("M", "4/4")
    num, den = _meter(meter)
    m_for_pattern = 3 if bar == 3 else 4
    pattern = PATTERNS[m_for_pattern]

    tempo = tempo or TEMPO.get(tune.name, tune.meta.get("quarter_bpm", 66))
    tempo = max(58, min(74, int(round(tempo))))

    tonic = tune.chords[0][1] if tune.chords else "C"
    intro_beats = intro * bar
    body_start = intro_beats
    tune_total = tune.total_beats
    outro_start = body_start + reps * tune_total
    total = outro_start + outro * bar

    midi = MIDIFile(1)
    track, ch = 0, 0
    midi.addTempo(track, 0, tempo)
    midi.addTimeSignature(track, 0, num, den, 24, 8)
    midi.addProgramChange(track, ch, 0, 0)

    # chord segments across the whole piece
    segments = [(0.0, intro_beats, tonic)]
    for rep in range(reps):
        base = body_start + rep * tune_total
        for i, (ct, sym) in enumerate(tune.chords):
            s = base + ct
            e = base + (tune.chords[i + 1][0] if i + 1 < len(tune.chords) else tune_total)
            segments.append((s, e, sym))
    segments.append((outro_start, outro_start + outro * bar, tonic))

    for s, e, sym in segments:
        _add_accompaniment(midi, track, ch, s, e, sym, bar, pattern,
                           rng, 44, 58)

    # melody
    for rep in range(reps):
        base = body_start + rep * tune_total
        vel_shift = 0 if rep == 0 else 2
        for st, dur, pitch in tune.notes:
            _add_note(midi, track, ch, pitch + transpose, base + st, dur,
                      66 + vel_shift, rng, jitter=0.008)

    # sustain pedal per bar
    b = 0.0
    while b < total - 1e-6:
        midi.addControllerEvent(track, ch, b, 64, 0)
        midi.addControllerEvent(track, ch, b + 0.05, 64, 127)
        midi.addControllerEvent(track, ch, b + bar * 0.95, 64, 0)
        b += bar

    out = Path(out_path) if out_path else MIDI_DIR / f"{tune.name}.mid"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "wb") as fh:
        midi.writeFile(fh)
    seconds = total * 60.0 / tempo
    print(f"[arrange] {out}  {total:.0f} beats, {seconds / 60:.1f} min, "
          f"tempo={tempo}, reps={reps}, transpose=+{transpose}")
    return out


def main():
    ap = argparse.ArgumentParser(description="Arrange an ABC lullaby to MIDI")
    ap.add_argument("abc", help="path to .abc file")
    ap.add_argument("--reps", type=int, default=2)
    ap.add_argument("--tempo", type=int, default=None)
    ap.add_argument("--transpose", type=int, default=12)
    ap.add_argument("--intro", type=int, default=2)
    ap.add_argument("--outro", type=int, default=2)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    tune = abclib.parse_file(args.abc)
    arrange(tune, reps=args.reps, tempo=args.tempo, transpose=args.transpose,
            intro=args.intro, outro=args.outro, seed=args.seed, out_path=args.out)


if __name__ == "__main__":
    main()
