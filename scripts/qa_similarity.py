#!/usr/bin/env python3
"""QA gate: measure pairwise CENS similarity of rendered tracks and fail if the
episode is too repetitive (mean > mean_max or any pair > pair_max)."""
import argparse
import glob
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fingerprint import cens, best_similarity  # noqa: E402


def check(directory, mean_max=0.85, pair_max=0.92):
    files = sorted(glob.glob(os.path.join(directory, "*.wav")))
    if len(files) < 2:
        print("[qa] need at least 2 tracks")
        return 0
    names = [os.path.basename(f)[:-4] for f in files]
    fp = {n: cens(f) for n, f in zip(names, files)}
    n = len(names)
    M = np.eye(n)
    for i in range(n):
        for j in range(i + 1, n):
            M[i, j] = M[j, i] = best_similarity(fp[names[i]], fp[names[j]])
    pairs = [M[i, j] for i in range(n) for j in range(i + 1, n)]
    mean = float(np.mean(pairs))
    mx = float(np.max(pairs))
    print(f"[qa] {n} tracks  mean={mean:.3f}  max={mx:.3f}  "
          f"(limits mean<={mean_max}, max<={pair_max})")
    ok = mean <= mean_max and mx <= pair_max
    if not ok:
        # list worst pairs
        worst = sorted(((M[i, j], names[i], names[j])
                        for i in range(n) for j in range(i + 1, n)),
                       reverse=True)[:5]
        for s, a, b in worst:
            print(f"  {s:.3f}  {a} / {b}")
    print("[qa] PASS" if ok else "[qa] FAIL")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", nargs="?", default="wav/render")
    ap.add_argument("--mean-max", type=float, default=0.85)
    ap.add_argument("--pair-max", type=float, default=0.92)
    args = ap.parse_args()
    sys.exit(check(args.dir, args.mean_max, args.pair_max))


if __name__ == "__main__":
    main()
