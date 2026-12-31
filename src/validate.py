#!/usr/bin/env python3
"""Validate the generated music against the cozy-mood guidelines.

Checks preset settings (major key, tempo, register, reverb) and, when a MIDI
file is given, scans the actual notes for low-register dissonance.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import compose  # noqa: E402

try:
    import mido
except ImportError:  # pragma: no cover
    mido = None

TEMPO_MIN, TEMPO_MAX = 60, 76
BASS_FLOOR = 48          # C3: nothing below this
REVERB_MAX = 0.75
BAD_INTERVALS = {1, 6, 11}  # minor 2nd, tritone, major 7th


def check_config(preset):
    errs = []
    p = compose.PRESETS[preset]
    if p["scale"] != "major":
        errs.append(f"scale is {p['scale']!r}, expected 'major'")
    if not (TEMPO_MIN <= p["tempo"] <= TEMPO_MAX):
        errs.append(f"tempo {p['tempo']} outside {TEMPO_MIN}-{TEMPO_MAX}")
    bass = compose.degree_pitch(p["root"], p["scale"], 0, -1)
    if bass < BASS_FLOOR:
        errs.append(f"tonic bass {bass} below floor {BASS_FLOOR}")
    if p.get("reverb", 0) > REVERB_MAX:
        errs.append(f"reverb {p['reverb']} too large (max {REVERB_MAX})")
    return errs


def _notes(path):
    if mido is None:
        raise RuntimeError("mido not installed")
    mid = mido.MidiFile(str(path))
    tpb = mid.ticks_per_beat
    tempo = 500000
    notes = []
    for track in mid.tracks:
        abs_tick = 0
        active = {}
        for msg in track:
            abs_tick += msg.time
            if msg.type == "set_tempo":
                tempo = msg.tempo
            elif msg.type == "note_on" and msg.velocity > 0:
                active.setdefault(msg.note, []).append(abs_tick)
            elif msg.type == "note_off" or (msg.type == "note_on" and msg.velocity == 0):
                starts = active.get(msg.note)
                if starts:
                    st = starts.pop(0)
                    notes.append((st, abs_tick, msg.note))
    sec = tempo / 1e6 / tpb
    return [(st * sec, en * sec, pitch) for st, en, pitch in notes], 60.0 / (tempo / 1e6)


def check_midi(path):
    errs = []
    notes, bpm = _notes(path)
    if not notes:
        return ["no notes found"]
    if not (TEMPO_MIN <= bpm <= TEMPO_MAX):
        errs.append(f"tempo {bpm:.1f} outside {TEMPO_MIN}-{TEMPO_MAX}")
    low = min(n[2] for n in notes)
    if low < BASS_FLOOR:
        errs.append(f"note {low} below register floor {BASS_FLOOR}")

    # low-register dissonance: simultaneous m2 / tritone / M7
    bad = 0
    for i in range(len(notes)):
        s1, e1, p1 = notes[i]
        if p1 >= 60:
            continue
        for j in range(i + 1, len(notes)):
            s2, e2, p2 = notes[j]
            if p2 >= 60:
                continue
            if s2 >= e1:
                break
            if s1 < e2 and s2 < e1:
                if (abs(p1 - p2) % 12) in BAD_INTERVALS:
                    bad += 1
    if bad:
        errs.append(f"{bad} low-register dissonant overlaps")
    return errs


def main():
    ap = argparse.ArgumentParser(description="Check music against mood guidelines")
    ap.add_argument("midi", nargs="?", default=None)
    ap.add_argument("--preset", default=None, choices=list(compose.PRESETS))
    args = ap.parse_args()
    if not args.midi and not args.preset:
        ap.error("give a MIDI path and/or --preset")

    ok = True
    if args.preset:
        errs = check_config(args.preset)
        if errs:
            ok = False
            print(f"[validate] {args.preset}: FAIL")
            for e in errs:
                print("  -", e)
        else:
            print(f"[validate] {args.preset}: config OK")
    if args.midi:
        errs = check_midi(args.midi)
        if errs:
            ok = False
            print(f"[validate] {args.midi}: FAIL")
            for e in errs:
                print("  -", e)
        else:
            print(f"[validate] {args.midi}: notes OK")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
