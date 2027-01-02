#!/usr/bin/env python3
"""Private reference analysis: chord progression, phrase period, bass/melody
patterns and dynamics from a benchmark excerpt (not committed)."""
import argparse
from collections import Counter

import numpy as np
import librosa
import pretty_midi

NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def chord_of(vec):
    v = vec / (np.linalg.norm(vec) + 1e-9)
    best = (-1.0, "C", "maj")
    for root in range(12):
        for q, ivs in (("maj", (0, 4, 7)), ("min", (0, 3, 7))):
            t = np.zeros(12)
            for iv in ivs:
                t[(root + iv) % 12] = 1
            t /= np.linalg.norm(t)
            s = float(v @ t)
            if s > best[0]:
                best = (s, NAMES[root], q)
    return best[1] + ("" if best[2] == "maj" else "m")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("wav")
    ap.add_argument("midi")
    ap.add_argument("--meter", type=int, default=4)
    ap.add_argument("--tempo", type=float, default=None)
    args = ap.parse_args()

    y, sr = librosa.load(args.wav, sr=22050, mono=True)
    chroma = librosa.feature.chroma_cens(y=y, sr=sr, hop_length=2048)
    frames_t = librosa.times_like(chroma[0], sr=sr, hop_length=2048)
    tempo, beats = librosa.beat.beat_track(y=y, sr=sr, hop_length=2048)
    bt = librosa.frames_to_time(beats, sr=sr, hop_length=2048)
    if args.tempo:
        bpm = args.tempo
        t0 = bt[0] if len(bt) else 0.0
        period = 60.0 / bpm
        n = int((frames_t[-1] - t0) / period)
        beats_time = t0 + np.arange(n + 1) * period
    else:
        bpm = float(np.atleast_1d(tempo)[0])
        beats_time = bt
    bars = [beats_time[i] for i in range(0, len(beats_time), args.meter)] + [frames_t[-1]]
    prog = []
    for i in range(len(bars) - 1):
        m = (frames_t >= bars[i]) & (frames_t < bars[i + 1])
        if m.sum():
            prog.append(chord_of(chroma[:, m].mean(axis=1)))
    print("tempo", round(bpm, 1), "bars", len(prog))
    print("first 32 bars:", " ".join(prog[:32]))
    # dominant period
    for p in range(2, 33):
        match = sum(1 for i, s in enumerate(prog) if s == prog[i % p]) / max(1, len(prog))
        if match > 0.9:
            print(f"dominant period: {p} bars (match {match:.2f})")
            print("  pattern:", " ".join(prog[:p]))
            break

    mid = pretty_midi.PrettyMIDI(args.midi)
    notes = sorted([(n.start, n.end, n.pitch, n.velocity)
                    for inst in mid.instruments for n in inst.notes])
    clusters = []
    for n in notes:
        if clusters and n[0] - clusters[-1][0] < 0.1:
            clusters[-1][1].append(n)
        else:
            clusters.append([n[0], [n]])
    lowest = [min(c[1], key=lambda x: x[2]) for c in clusters]
    highest = [max(c[1], key=lambda x: x[2]) for c in clusters]
    bass = [n for n in lowest if n[2] <= 57]
    bar_len = 60.0 / float(np.atleast_1d(tempo)[0]) * args.meter
    dur = notes[-1][1] - notes[0][0]
    print("\nbass notes", len(bass), "per bar", round(len(bass) / (dur / bar_len), 2))
    print("bass pitch", min(n[2] for n in bass), "~", max(n[2] for n in bass))
    bp = [n[2] for n in bass]
    print("bass intervals", Counter(abs(bp[i + 1] - bp[i]) for i in range(len(bp) - 1)).most_common(6))
    mp = [n[2] for n in highest]
    mi = [abs(mp[i + 1] - mp[i]) for i in range(len(mp) - 1)]
    print("melody range", min(mp), "~", max(mp),
          "mean|int|", round(float(np.mean(mi)), 2),
          "leap>=5", round(float(np.mean(np.array(mi) >= 5)), 2))
    md = [n[1] - n[0] for n in highest]
    print("melody short<0.2s", round(float(np.mean(np.array(md) < 0.2)), 3))
    vel = [n[3] for n in notes]
    print("velocity mean/std", round(float(np.mean(vel)), 1), round(float(np.std(vel)), 1))


if __name__ == "__main__":
    main()
