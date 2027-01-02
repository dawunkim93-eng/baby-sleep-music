#!/usr/bin/env python3
"""Measure timbre/pattern gaps between our output and the reference.

Groups: reference excerpts, our post-master segments, our pre-master tracks.
Prints a per-feature comparison with normalized gaps.
"""
import argparse
import glob
import os

import numpy as np
import librosa
import soundfile as sf
import pyloudnorm as pyln

from basic_pitch.inference import Model, predict
from basic_pitch import ICASSP_2022_MODEL_PATH


def feat(path, model):
    y, sr = librosa.load(path, sr=22050, mono=True)
    dur = len(y) / sr
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=20).mean(axis=1)
    contrast = librosa.feature.spectral_contrast(y=y, sr=sr).mean(axis=1)
    centroid = float(np.mean(librosa.feature.spectral_centroid(y=y, sr=sr)))
    rolloff = float(np.mean(librosa.feature.spectral_rolloff(y=y, sr=sr, roll_percent=0.85)))
    flatness = float(np.mean(librosa.feature.spectral_flatness(y=y)))
    bandwidth = float(np.mean(librosa.feature.spectral_bandwidth(y=y, sr=sr)))
    zcr = float(np.mean(librosa.feature.zero_crossing_rate(y)))
    D = librosa.stft(y); H, P = librosa.decompose.hpss(D)
    hratio = float(np.sum(np.abs(H) ** 2) /
                   (np.sum(np.abs(H) ** 2) + np.sum(np.abs(P) ** 2) + 1e-12))

    ys, sr2 = sf.read(path, always_2d=True)
    meter = pyln.Meter(sr2)
    lufs_st = float(meter.integrated_loudness(ys))
    mono = ys.mean(axis=1)
    lufs_mono = float(meter.integrated_loudness(mono))
    peak = float(20 * np.log10(max(1e-9, np.max(np.abs(ys)))))
    rms = librosa.feature.rms(y=y)[0]
    rms_db = 20 * np.log10(np.maximum(rms, 1e-8))
    crest = float(peak - np.mean(rms_db))
    rms_std = float(np.std(rms_db))
    if ys.shape[1] > 1:
        mid = (ys[:, 0] + ys[:, 1]) / 2
        side = (ys[:, 0] - ys[:, 1]) / 2
        width = float(np.sqrt(np.mean(side ** 2)) / (np.sqrt(np.mean(mid ** 2)) + 1e-9))
        corr = float(np.corrcoef(ys[:, 0], ys[:, 1])[0, 1])
    else:
        width, corr = 0.0, 1.0

    tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
    tempo = float(np.atleast_1d(tempo)[0])
    onsets = librosa.onset.onset_detect(y=y, sr=sr, units="time")
    onset_rate = len(onsets) / dur
    iois = np.diff(onsets) if len(onsets) > 1 else np.array([0.0])
    ioi_mean, ioi_std = float(np.mean(iois)), float(np.std(iois))
    hist, _ = np.histogram(iois, bins=20)
    p = hist / max(1, hist.sum())
    ioi_ent = float(-np.sum(p[p > 0] * np.log2(p[p > 0])))

    _, _, ne = predict(path, model)
    notes = sorted(ne, key=lambda x: x[0])
    pitches = [n[2] for n in notes] or [0]
    clusters = []
    for n in notes:
        if clusters and n[0] - clusters[-1][0] < 0.10:
            clusters[-1][1].append(n)
        else:
            clusters.append([n[0], [n]])
    lowest = [min(c[1], key=lambda x: x[2]) for c in clusters]
    bass = [n for n in lowest if n[2] <= 57]
    beat = 60.0 / tempo if tempo > 0 else 1.0
    bar = beat * 4
    bass_per_bar = len(bass) / (dur / bar) if dur > 0 else 0.0
    mel = [max(c[1], key=lambda x: x[2]) for c in clusters]
    ints = [int(round(mel[i + 1][2] - mel[i][2])) for i in range(len(mel) - 1)]
    int_mean_abs = float(np.mean(np.abs(ints))) if ints else 0.0
    ih, _ = np.histogram(ints, bins=np.arange(-25, 26))
    ip = ih / max(1, ih.sum())
    int_ent = float(-np.sum(ip[ip > 0] * np.log2(ip[ip > 0])))
    durs = [n[1] - n[0] for n in notes]
    amps = [n[3] for n in notes]

    return dict(
        tempo=tempo, onset_rate=onset_rate, ioi_mean=ioi_mean, ioi_std=ioi_std,
        ioi_ent=ioi_ent, centroid=centroid, rolloff=rolloff, flatness=flatness,
        bandwidth=bandwidth, zcr=zcr, hratio=hratio, lufs_st=lufs_st,
        lufs_mono=lufs_mono, mono_loss=lufs_mono - lufs_st, peak=peak,
        crest=crest, rms_std=rms_std, width=width, corr=corr,
        note_density=len(notes) / dur, pitch_min=min(pitches),
        pitch_med=float(np.median(pitches)), pitch_max=max(pitches),
        bass_per_bar=bass_per_bar, int_mean_abs=int_mean_abs, int_ent=int_ent,
        note_dur=float(np.median(durs)) if durs else 0.0,
        amp_mean=float(np.mean(amps)) if amps else 0.0,
        amp_std=float(np.std(amps)) if amps else 0.0,
        mfcc=mfcc, contrast=contrast,
    )


def group(dirp, model):
    files = sorted(glob.glob(os.path.join(dirp, "*.wav")))
    return [feat(f, model) for f in files]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", default="benchmarks/gap/ref")
    ap.add_argument("--post", default="benchmarks/gap/post")
    ap.add_argument("--pre", default="benchmarks/gap/pre")
    args = ap.parse_args()
    model = Model(ICASSP_2022_MODEL_PATH)
    R = group(args.ref, model)
    P = group(args.post, model)
    Q = group(args.pre, model)

    scalars = ["tempo", "onset_rate", "ioi_ent", "centroid", "rolloff", "flatness",
               "bandwidth", "zcr", "hratio", "lufs_st", "mono_loss", "peak",
               "crest", "rms_std", "width", "corr", "note_density",
               "pitch_min", "pitch_med", "pitch_max", "bass_per_bar",
               "int_mean_abs", "int_ent", "note_dur", "amp_mean"]

    def mean(xs, k): return float(np.mean([x[k] for x in xs]))
    def std(xs, k): return float(np.std([x[k] for x in xs]))

    rows = []
    for k in scalars:
        r = mean(R, k); s = std(R, k)
        p = mean(P, k); q = mean(Q, k)
        zpost = (p - r) / s if s > 1e-9 else 0.0
        zpre = (q - r) / s if s > 1e-9 else 0.0
        rows.append((abs(zpost), k, r, s, p, q, zpost, zpre))
    rows.sort(reverse=True)
    print(f"{'feature':14s} {'ref':>9s} {'std':>8s} {'post':>9s} {'pre':>9s} {'z_post':>7s} {'z_pre':>7s}")
    for _, k, r, s, p, q, zp, zq in rows:
        print(f"{k:14s} {r:9.3f} {s:8.3f} {p:9.3f} {q:9.3f} {zp:7.2f} {zq:7.2f}")

    def cos(a, b):
        a = a / (np.linalg.norm(a) + 1e-9); b = b / (np.linalg.norm(b) + 1e-9)
        return float(a @ b)
    rm = np.mean([x["mfcc"] for x in R], axis=0)
    pm = np.mean([x["mfcc"] for x in P], axis=0)
    qm = np.mean([x["mfcc"] for x in Q], axis=0)
    rc = np.mean([x["contrast"] for x in R], axis=0)
    pc = np.mean([x["contrast"] for x in P], axis=0)
    qc = np.mean([x["contrast"] for x in Q], axis=0)
    print("\nMFCC cosine  ref-post", round(cos(rm, pm), 3), " ref-pre", round(cos(rm, qm), 3))
    print("Contrast cos ref-post", round(cos(rc, pc), 3), " ref-pre", round(cos(rc, qc), 3))


if __name__ == "__main__":
    main()
