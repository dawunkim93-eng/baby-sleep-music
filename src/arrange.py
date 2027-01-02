#!/usr/bin/env python3
"""Arrange an ABC lullaby into a soft, 'silent-piano' style piano MIDI.

Soft profile: low velocities (finger weight, no striking), legato melody,
left-hand root-fifth-third-fifth broken chords ("do-sol-mi-sol"), long sustain
pedal, slow steady tempo. The left hand stays low around C3 for a warm cradle.
"""
import argparse
import math
import random
from pathlib import Path

from midiutil import MIDIFile

import abclib
import chords as chordlib

ROOT = Path(__file__).resolve().parent.parent
MIDI_DIR = ROOT / "midi"

TEMPO = {
    "twinkle": 72, "brahms": 68, "schubert": 60, "flies": 64, "template": 68,
}

CHORD_BASE = 60
BASS_BASE = 48          # left hand around C3
CRADLE = [0, 2, 1, 2]   # root, fifth, third, fifth

# reference-style quarter-note bass (indices into [root, third, fifth])
BASS_PATTERNS = {
    4: [[0, 0, 0, 2], [0, 0, 0, 2], [0, 0, 2, 0], [0, 1, 2, 0]],
    3: [[0, 0, 2], [0, 0, 2], [0, 0, 0], [0, 1, 2]],
}

# velocity ranges
MEL_VEL = (20, 34)
LH_VEL = (10, 22)


def _meter(m):
    try:
        num, den = m.split("/")
        return int(num), int(den)
    except Exception:
        return 4, 4


def _add_note(midi, track, ch, pitch, start, dur, vel, rng, jitter=0.004, vj=2,
              lag=0.0):
    t = max(0.0, start + lag + rng.uniform(-jitter, jitter))
    v = int(max(1, min(127, vel + rng.randint(-vj, vj))))
    midi.addNote(track, ch, int(pitch), t, max(0.1, dur), v)


def _add_bass_quarter(midi, track, ch, seg_start, seg_end, symbol, bar_beats,
                      rng, key_shift=0, next_symbol=None):
    """Sparse quarter-note bass; the last beat may step toward the next chord."""
    base = chordlib.chord_pitches(symbol, BASS_BASE)
    root, third, fifth = base[0], base[1], base[2]
    tones = [root + key_shift, third + key_shift, fifth + key_shift]
    root_k = root + key_shift
    allowed = {(s + key_shift) % 12 for s in (0, 2, 4, 5, 7, 9, 11)}
    next_root = None
    if next_symbol:
        next_root = chordlib.bass_pitch(next_symbol, BASS_BASE) + key_shift
    n_beats = int(round(bar_beats))
    pats = BASS_PATTERNS[3 if n_beats == 3 else 4]
    b = seg_start
    while b < seg_end - 1e-6:
        bar_index = int(round(b / bar_beats))
        pat = pats[(bar_index // 4) % len(pats)]
        for i in range(n_beats):
            t = b + i
            if t >= seg_end - 1e-6:
                continue
            pitch = tones[pat[i % len(pat)] % len(tones)]
            if (next_root is not None and i == n_beats - 1
                    and abs(next_root - root_k) >= 3):
                lo, hi = min(root_k, next_root), max(root_k, next_root)
                cands = [c for c in range(lo + 1, hi) if c % 12 in allowed]
                if cands:
                    pitch = min(cands, key=lambda c: abs(
                        c - (root_k + (2 if next_root > root_k else -2))))
            vel = rng.randint(*LH_VEL)
            if i == 0:
                vel = min(LH_VEL[1], vel + 4)
            _add_note(midi, track, ch, pitch, t, 0.6, vel, rng, lag=0.008)
        b += bar_beats


def _add_cradle(midi, track, ch, seg_start, seg_end, symbol, bar_beats, rng,
                key_shift=0):
    """Left hand: root-fifth-third-fifth in eighth notes, low register."""
    tones = [p + key_shift for p in chordlib.chord_pitches(symbol, BASS_BASE)]
    b = seg_start
    n_eighths = int(round(bar_beats * 2))
    while b < seg_end - 1e-6:
        for i in range(n_eighths):
            t = b + i * 0.5
            if t >= seg_end - 1e-6:
                continue
            idx = CRADLE[i % len(CRADLE)]
            pitch = tones[idx % len(tones)]
            vel = rng.randint(*LH_VEL)
            if i == 0:              # gentle emphasis on the root
                vel = min(LH_VEL[1], vel + 4)
            _add_note(midi, track, ch, pitch, t, 0.45, vel, rng, lag=0.008)
        b += bar_beats


def arrange(tune, reps=2, tempo=None, transpose=0, intro=2, outro=2,
            seed=1, out_path=None, soft=True, key_shift=None, tempo_exact=False,
            pad_out=None, bass_style="quarter", expressiveness=1.0,
            rhythm_variation=0.0):
    rng = random.Random(seed)
    bar = tune.bar_beats
    meter = tune.meta.get("M", "4/4")
    num, den = _meter(meter)

    tempo = tempo or TEMPO.get(tune.name, tune.meta.get("quarter_bpm", 64))
    if tempo_exact:
        tempo = max(40, min(100, int(round(tempo))))
    elif soft:
        tempo = max(60, min(76, int(round(tempo))))
    else:
        tempo = max(58, min(74, int(round(tempo))))
    if key_shift is None:
        key_shift = 0

    tonic = tune.chords[0][1] if tune.chords else "C"
    intro_beats = intro * bar
    body_start = intro_beats
    tune_total = tune.total_beats
    outro_start = body_start + reps * tune_total
    total = outro_start + outro * bar

    midi = MIDIFile(1)
    track, ch = 0, 0
    mel_ch = 1  # separate channel so melody/accompaniment can share pitches
    midi.addTempo(track, 0, tempo)
    midi.addTimeSignature(track, 0, num, den, 24, 8)
    midi.addProgramChange(track, ch, 0, 0)
    midi.addProgramChange(track, mel_ch, 0, 0)

    segments = [(0.0, intro_beats, tonic)]
    for rep in range(reps):
        base = body_start + rep * tune_total
        for i, (ct, sym) in enumerate(tune.chords):
            s = base + ct
            e = base + (tune.chords[i + 1][0] if i + 1 < len(tune.chords) else tune_total)
            segments.append((s, e, sym))
    segments.append((outro_start, outro_start + outro * bar, tonic))

    for si, (s, e, sym) in enumerate(segments):
        nxt = segments[si + 1][2] if si + 1 < len(segments) else None
        if bass_style == "cradle":
            _add_cradle(midi, track, ch, s, e, sym, bar, rng, key_shift)
        else:
            _add_bass_quarter(midi, track, ch, s, e, sym, bar, rng, key_shift,
                              next_symbol=nxt)
        # long sustain pedal, re-pedalled at each chord segment (both channels)
        for c in (ch, mel_ch):
            midi.addControllerEvent(track, c, s + 0.02, 64, 0)
            midi.addControllerEvent(track, c, s + 0.05, 64, 127)
            midi.addControllerEvent(track, c, max(s + 0.2, e - 0.06), 64, 0)

    # melody: legato + phrase dynamics + grace notes + optional rhythm variation
    phrase_len = 4.0 * bar
    allowed = {(s + key_shift) % 12 for s in (0, 2, 4, 5, 7, 9, 11)}

    def _passing_tone(p, nxt):
        lo, hi = min(p, nxt), max(p, nxt)
        cands = [c for c in range(lo + 1, hi) if c % 12 in allowed]
        if cands:
            return min(cands, key=lambda c: abs(c - (p + (2 if nxt > p else -2))))
        for c in (p + 2, p - 2):
            if c % 12 in allowed and c != p:
                return c
        return None

    for rep in range(reps):
        base = body_start + rep * tune_total
        rep_notes = [(base + st, dur, pitch + transpose + key_shift)
                     for st, dur, pitch in tune.notes]
        events = []
        for i, (st, dur, pitch) in enumerate(rep_notes):
            if i + 1 < len(rep_notes):
                nst, _, npitch = rep_notes[i + 1]
                gap = nst - st
                if npitch != pitch:
                    dur = max(dur, gap + 0.02)
                else:
                    dur = max(dur, gap - 0.01)
            shifted = st
            if rhythm_variation > 0 and abs((st % 1.0) - 0.5) < 0.08:
                shifted = st + 0.07 * rhythm_variation
            if (rhythm_variation > 0 and dur >= 1.0 and i + 1 < len(rep_notes)
                    and (rep_notes[i + 1][0] - st) >= 1.0
                    and rng.random() < 0.12 * rhythm_variation):
                pp = _passing_tone(pitch, rep_notes[i + 1][2])
                if pp is not None:
                    events.append((shifted, 0.5, pitch))
                    events.append((shifted + 0.5, 0.5, pp))
                    continue
            events.append((shifted, dur, pitch))

        for i, (st, dur, pitch) in enumerate(events):
            local = st - base
            ppos = (local % phrase_len) / phrase_len if phrase_len else 0.0
            arc = math.sin(math.pi * ppos)
            vel = rng.randint(16, 38) + int(20 * expressiveness * arc)
            if ppos < 0.08:
                vel += int(8 * expressiveness)
            vel = max(12, min(64, vel))
            shift = 0.0
            if expressiveness > 0:
                if ppos > 0.85:
                    shift = 0.05 * expressiveness * ((ppos - 0.85) / 0.15)
                elif ppos < 0.05:
                    shift = 0.02 * expressiveness
            st2 = st + shift
            dur2 = max(0.1, dur - shift)
            _add_note(midi, track, mel_ch, pitch, st2, dur2, vel, rng)
            if i > 0 and rng.random() < 0.12 * expressiveness:
                prev_pitch = events[i - 1][2]
                g = None
                for c in (pitch - 2, pitch + 2, pitch - 1, pitch + 1):
                    if c != prev_pitch and c != pitch and c % 12 in allowed:
                        g = c
                        break
                if g is not None:
                    _add_note(midi, track, mel_ch, g, max(0.0, st2 - 0.1),
                              0.1, max(10, vel - 8), rng)

    out = Path(out_path) if out_path else MIDI_DIR / f"{tune.name}.mid"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "wb") as fh:
        midi.writeFile(fh)

    # optional low warm-pad layer (separate MIDI, rendered with a GM pad)
    if pad_out:
        pad = MIDIFile(1)
        pt, pch = 0, 0
        pad.addTempo(pt, 0, tempo)
        pad.addTimeSignature(pt, 0, num, den, 24, 8)
        pad.addProgramChange(pt, pch, 0, 89)  # GM 89: Pad 2 (warm)
        for s, e, sym in segments:
            root = chordlib.bass_pitch(sym, 43) + key_shift
            dur = max(0.6, e - s)
            pad.addNote(pt, pch, root, s, dur, 40)
            pad.addNote(pt, pch, root + 7, s, dur, 32)
        pad_out = Path(pad_out)
        pad_out.parent.mkdir(parents=True, exist_ok=True)
        with open(pad_out, "wb") as fh:
            pad.writeFile(fh)
    seconds = total * 60.0 / tempo
    print(f"[arrange] {out}  {total:.0f} beats, {seconds/60:.1f} min, "
          f"tempo={tempo}, soft={soft}")
    return out


def main():
    ap = argparse.ArgumentParser(description="Arrange an ABC lullaby (soft touch)")
    ap.add_argument("abc")
    ap.add_argument("--reps", type=int, default=2)
    ap.add_argument("--tempo", type=int, default=None)
    ap.add_argument("--transpose", type=int, default=0)
    ap.add_argument("--intro", type=int, default=2)
    ap.add_argument("--outro", type=int, default=2)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default=None)
    ap.add_argument("--bright", action="store_true", help="disable soft profile")
    ap.add_argument("--key-shift", type=int, default=None,
                    help="semitones to transpose melody+chords")
    ap.add_argument("--tempo-exact", action="store_true", help="use --tempo as-is")
    ap.add_argument("--pad-midi", default=None, help="write a low pad MIDI here")
    ap.add_argument("--bass", choices=["quarter", "cradle"], default="quarter")
    ap.add_argument("--expressiveness", type=float, default=1.0)
    ap.add_argument("--rhythm", type=float, default=0.0)
    args = ap.parse_args()
    tune = abclib.parse_file(args.abc)
    arrange(tune, reps=args.reps, tempo=args.tempo, transpose=args.transpose,
            intro=args.intro, outro=args.outro, seed=args.seed,
            out_path=args.out, soft=not args.bright, key_shift=args.key_shift,
            tempo_exact=args.tempo_exact, pad_out=args.pad_midi,
            bass_style=args.bass, expressiveness=args.expressiveness,
            rhythm_variation=args.rhythm)


if __name__ == "__main__":
    main()
