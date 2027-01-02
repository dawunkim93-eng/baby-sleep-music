#!/usr/bin/env python3
"""Analyze the lowest voice (left hand / bass) of a MIDI transcription."""
import argparse
from collections import Counter

import numpy as np
import pretty_midi


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("midi")
    ap.add_argument("--tempo", type=float, default=80.7)
    ap.add_argument("--meter", type=int, default=4)
    ap.add_argument("--bass-max", type=int, default=57, help="bass pitch ceiling")
    args = ap.parse_args()

    mid = pretty_midi.PrettyMIDI(args.midi)
    notes = [(n.start, n.end, n.pitch, n.velocity)
             for inst in mid.instruments for n in inst.notes]
    notes.sort()
    if not notes:
        print("no notes"); return

    # cluster near-simultaneous onsets (0.1s) and take the lowest note
    clusters = []
    for n in notes:
        if clusters and n[0] - clusters[-1][0] < 0.10:
            clusters[-1][1].append(n)
        else:
            clusters.append([n[0], [n]])
    lowest = [min(ns, key=lambda x: x[2]) for _, ns in clusters]
    bass = [n for n in lowest if n[2] <= args.bass_max]

    dur = max(n[1] for n in notes) - min(n[0] for n in notes)
    beat = 60.0 / args.tempo
    bar = beat * args.meter

    pitches = [n[2] for n in bass]
    starts = [n[0] for n in bass]
    intervals = [abs(int(pitches[i + 1] - pitches[i])) for i in range(len(pitches) - 1)]
    beats_in_bar = [((s / bar) % 1.0) * args.meter for s in starts]
    rounded_beats = [round(b * 2) / 2 for b in beats_in_bar]
    dur_notes = [n[1] - n[0] for n in bass]

    print(f"midi={args.midi} dur={dur:.1f}s tempo={args.tempo} meter={args.meter}/4")
    print(f"notes total={len(notes)}  bass notes={len(bass)}")
    print(f"bass pitch min/median/max = {min(pitches)}/{int(np.median(pitches))}/{max(pitches)}")
    print(f"bass notes per bar = {len(bass) / (dur / bar):.2f}")
    print(f"bass note duration median = {np.median(dur_notes):.2f}s")
    print("intervals:", Counter(intervals).most_common(8))
    print("beat positions in bar:", Counter(rounded_beats).most_common(8))
    print("first 24 bass (start, pitch):")
    for s, p in list(zip(starts, pitches))[:24]:
        print(f"  {s:6.2f}  {p}")


if __name__ == "__main__":
    main()
