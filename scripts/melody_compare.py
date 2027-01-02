#!/usr/bin/env python3
"""Compare melody variation/technique between MIDI files.

Melody = highest note per onset cluster. Measures interval/contour, rhythm,
note lengths (ornaments), offbeat ratio and motif repetition.
"""
import argparse
from collections import Counter

import numpy as np
import pretty_midi


def melody_notes(path):
    mid = pretty_midi.PrettyMIDI(path)
    notes = sorted([(n.start, n.end, n.pitch, n.velocity)
                    for inst in mid.instruments for n in inst.notes])
    clusters = []
    for n in notes:
        if clusters and n[0] - clusters[-1][0] < 0.12:
            clusters[-1][1].append(n)
        else:
            clusters.append([n[0], [n]])
    mel = [max(c[1], key=lambda x: x[2]) for c in clusters]
    tempos = mid.get_tempo_changes()[1]
    tempo = float(tempos[0]) if len(tempos) else 120.0
    return mel, tempo


def analyze(path, tempo=None):
    mel, mid_tempo = melody_notes(path)
    if not mel:
        return None
    tempo = tempo or mid_tempo
    beat = 60.0 / tempo
    pitches = np.array([n[2] for n in mel], float)
    starts = np.array([n[0] for n in mel])
    durs = np.array([n[1] - n[0] for n in mel])
    ints = np.diff(pitches)
    absi = np.abs(ints)
    dur_total = max(1e-9, starts[-1] - starts[0])
    beatpos = starts / beat
    offbeat = float(np.mean(np.minimum(beatpos % 1.0, 1 - beatpos % 1.0) > 0.15))
    # motif: 3-interval n-grams
    grams = [tuple(ints[i:i + 3]) for i in range(len(ints) - 2)]
    motif_repeat = 1 - (len(set(grams)) / len(grams)) if grams else 0.0
    return dict(
        n=len(mel), range=int(pitches.max() - pitches.min()),
        mean_abs=float(absi.mean()) if len(absi) else 0.0,
        step_ratio=float(np.mean((absi >= 1) & (absi <= 2))) if len(absi) else 0.0,
        leap_ratio=float(np.mean(absi >= 5)) if len(absi) else 0.0,
        repeat_ratio=float(np.mean(absi == 0)) if len(absi) else 0.0,
        up_ratio=float(np.mean(ints > 0)) if len(ints) else 0.0,
        dur_med=float(np.median(durs)),
        short_ratio=float(np.mean(durs < 0.2)),
        ornament_per_s=float(np.sum(durs < 0.15) / dur_total),
        onsets_per_beat=float(len(mel) / (dur_total / beat)),
        offbeat_ratio=offbeat,
        motif_repeat=motif_repeat,
        vel_std=float(np.std([n[3] for n in mel])),
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--ref-tempo", type=float, default=None)
    ap.add_argument("--ours", action="append", default=[], help="label=path")
    args = ap.parse_args()
    rows = [("REF", analyze(args.ref, args.ref_tempo))]
    for spec in args.ours:
        label, path = spec.split("=", 1)
        rows.append((label, analyze(path)))
    keys = list(rows[0][1].keys())
    print(f"{'feature':16s}" + "".join(f"{r[0]:>14s}" for r in rows))
    for k in keys:
        line = f"{k:16s}"
        for _, d in rows:
            v = d.get(k)
            line += f"{v:14.3f}" if isinstance(v, float) else f"{v:14d}"
        print(line)


if __name__ == "__main__":
    main()
