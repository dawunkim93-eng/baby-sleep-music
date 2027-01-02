#!/usr/bin/env python3
"""Reuse analysis: compare excerpts with three complementary metrics.

1. MFCC mean      -> same recording (timbre)
2. CENS chroma    -> same tonal/harmonic material (time-aligned, transposition-robust)
3. Basic Pitch    -> note chroma (transposition-invariant) + melodic interval hist
"""
import glob
import os
import sys

import numpy as np
import librosa

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fingerprint import best_similarity  # noqa: E402
from basic_pitch.inference import Model, predict  # noqa: E402
from basic_pitch import ICASSP_2022_MODEL_PATH  # noqa: E402


def cens(y, sr):
    C = librosa.feature.chroma_cens(y=y, sr=sr, hop_length=4096)
    return C / (np.linalg.norm(C, axis=0, keepdims=True) + 1e-9)


def mfcc_mean(y, sr):
    m = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=20)
    v = m.mean(axis=1)
    return v / (np.linalg.norm(v) + 1e-9)


def note_features(model, path):
    _, _, ne = predict(path, model)
    chroma = np.zeros(12)
    for st, en, p, amp, _ in ne:
        chroma[int(p) % 12] += max(0.01, en - st)
    chroma /= (np.linalg.norm(chroma) + 1e-9)
    notes = sorted(ne, key=lambda x: x[0])
    clusters = []
    for n in notes:
        if clusters and n[0] - clusters[-1][0] < 0.10:
            clusters[-1][1].append(n)
        else:
            clusters.append([n[0], [n]])
    mel = [max(c[1], key=lambda x: x[2]) for c in clusters]
    ints = [int(round(mel[i + 1][2] - mel[i][2])) for i in range(len(mel) - 1)]
    hist = np.zeros(49)
    for d in ints:
        if -24 <= d <= 24:
            hist[d + 24] += 1
    hist /= (np.linalg.norm(hist) + 1e-9)
    return chroma, hist


def rot_sim(a, b):
    return max(float(a @ np.roll(b, k)) for k in range(12))


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else "benchmarks/reuse"
    files = sorted(glob.glob(os.path.join(d, "*.wav")))
    names = [os.path.basename(f)[:-4] for f in files]
    model = Model(ICASSP_2022_MODEL_PATH)
    feats = {}
    for f, n in zip(files, names):
        y, sr = librosa.load(f, sr=22050, mono=True)
        ch, ih = note_features(model, f)
        feats[n] = dict(cens=cens(y, sr), mfcc=mfcc_mean(y, sr), chroma=ch, interval=ih)
        print("done", n)

    N = len(names)
    Mm = np.eye(N); Mc = np.eye(N); Mh = np.eye(N); Mi = np.eye(N)
    for i in range(N):
        for j in range(i + 1, N):
            a, b = feats[names[i]], feats[names[j]]
            Mm[i, j] = Mm[j, i] = float(a["mfcc"] @ b["mfcc"])
            Mc[i, j] = Mc[j, i] = best_similarity(a["cens"], b["cens"])
            Mh[i, j] = Mh[j, i] = rot_sim(a["chroma"], b["chroma"])
            Mi[i, j] = Mi[j, i] = float(a["interval"] @ b["interval"])

    j = [i for i, n in enumerate(names) if n.startswith("j_")]
    def summarize(M, label, idx):
        vals = [M[a, b] for a in idx for b in idx if a < b]
        print(f"{label:14s} within-j mean={np.mean(vals):.3f} max={np.max(vals):.3f}")
    print(f"excerpts={N}")
    for M, lab in ((Mm, "MFCC(timbre)"), (Mc, "CENS(tonal)"),
                   (Mh, "noteChroma"), (Mi, "interval")):
        summarize(M, lab, j)
        allv = [M[a, b] for a in range(N) for b in range(N) if a < b]
        print(f"{'':14s} all     mean={np.mean(allv):.3f} max={np.max(allv):.3f}")

    # top pairs by combined evidence
    pairs = []
    for a in range(N):
        for b in range(a + 1, N):
            pairs.append((Mm[a, b] + Mh[a, b] + Mi[a, b], names[a], names[b],
                          Mm[a, b], Mc[a, b], Mh[a, b], Mi[a, b]))
    pairs.sort(reverse=True)
    print("\ntop pairs (sum, mfcc, cens, chroma, interval):")
    for s, a, b, m, c, h, iv in pairs[:15]:
        print(f"  {a:20s} {b:20s} {m:.3f} {c:.3f} {h:.3f} {iv:.3f}")


if __name__ == "__main__":
    main()
