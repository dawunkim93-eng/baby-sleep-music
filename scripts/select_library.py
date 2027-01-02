#!/usr/bin/env python3
"""Select a diverse subset of tracks from a library directory, minimizing the
maximum pairwise CENS similarity (greedy farthest-point selection)."""
import argparse
import glob
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fingerprint import cens, best_similarity  # noqa: E402


def select(files, n):
    names = [os.path.basename(f)[:-4] for f in files]
    fp = {nm: cens(f) for nm, f in zip(names, files)}
    N = len(names)
    M = np.eye(N)
    for i in range(N):
        for j in range(i + 1, N):
            M[i, j] = M[j, i] = best_similarity(fp[names[i]], fp[names[j]])

    selected = [0]
    remaining = set(range(1, N))
    while len(selected) < min(n, N) and remaining:
        best_i, best_score = None, None
        for i in remaining:
            score = max(M[i, j] for j in selected)
            if best_score is None or score < best_score:
                best_i, best_score = i, score
        selected.append(best_i)
        remaining.discard(best_i)

    pairs = [M[i, j] for a, i in enumerate(selected) for j in selected[a + 1:]]
    return [names[i] for i in selected], (float(np.mean(pairs)) if pairs else 0.0,
                                          float(np.max(pairs)) if pairs else 0.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", nargs="?", default="wav/qa")
    ap.add_argument("-n", type=int, default=6)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    files = sorted(glob.glob(os.path.join(args.dir, "*.wav")))
    chosen, (mean, mx) = select(files, args.n)
    for c in chosen:
        print(os.path.join(args.dir, c + ".wav"))
    print(f"# selected {len(chosen)}  mean={mean:.3f} max={mx:.3f}", file=sys.stderr)
    if args.out:
        with open(args.out, "w") as f:
            for c in chosen:
                f.write(os.path.join(args.dir, c + ".wav") + "\n")


if __name__ == "__main__":
    main()
