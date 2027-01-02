#!/usr/bin/env python3
"""Detect melody/track reuse across video excerpts using CENS chroma
fingerprints. Prints a pairwise similarity matrix (max diagonal-mean cosine).

Private analysis only: excerpts are deleted after; only scores are kept.
"""
import argparse
import glob
import os

import numpy as np
import librosa


def cens(path):
    y, sr = librosa.load(path, sr=22050, mono=True)
    C = librosa.feature.chroma_cens(y=y, sr=sr, hop_length=2048)
    C = C / (np.linalg.norm(C, axis=0, keepdims=True) + 1e-9)
    return C


def best_similarity(A, B, min_overlap=20):
    S = A.T @ B  # (Ta, Tb) cosine similarity per frame pair
    Ta, Tb = S.shape
    best = 0.0
    for k in range(-Ta + 1, Tb):
        d = np.diagonal(S, offset=k)
        if len(d) >= min_overlap:
            best = max(best, float(d.mean()))
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", nargs="?", default="benchmarks/fp")
    args = ap.parse_args()
    files = sorted(glob.glob(os.path.join(args.dir, "*.wav")))
    names = []
    for f in files:
        b = os.path.basename(f)[:-4]
        if b.startswith("fp_"):
            b = b[3:]
        names.append(b)
    fp = {n: cens(f) for n, f in zip(names, files)}

    n = len(names)
    M = np.zeros((n, n))
    for i in range(n):
        for j in range(i, n):
            if i == j:
                M[i, j] = 1.0
            else:
                s = best_similarity(fp[names[i]], fp[names[j]])
                M[i, j] = M[j, i] = s

    print("Similarity matrix (max diagonal-mean CENS cosine):")
    header = "".ljust(20) + " ".join(f"{k:>10}" for k in range(n))
    print(header)
    for i in range(n):
        print(names[i][:19].ljust(20) + " ".join(f"{M[i, j]:10.3f}" for j in range(n)))

    # summaries
    all_pairs = [M[i, j] for i in range(n) for j in range(i + 1, n)]
    print("\nAll pairs: mean", round(float(np.mean(all_pairs)), 3),
          "max", round(float(np.max(all_pairs)), 3))
    jnames = [f"jAsJXbSw5Pg_{p}" for p in ("20", "50", "80")]
    if all(x in names for x in jnames):
        same = [names.index(x) for x in jnames]
        within = [M[a, b] for a in same for b in same if a < b]
        cross = [M[i, j] for i in range(n) for j in range(i + 1, n)
                 if not (i in same and j in same)]
        print("Within-video (jAsJ 20/50/80):", [round(x, 3) for x in within],
              "mean", round(float(np.mean(within)), 3))
        print("Cross-video pairs: mean", round(float(np.mean(cross)), 3),
              "max", round(float(np.max(cross)), 3))
    print("\ninterpretation:")
    print(" ~0.90+ = same/very similar tonal content; <0.80 = more distinct")


if __name__ == "__main__":
    main()
