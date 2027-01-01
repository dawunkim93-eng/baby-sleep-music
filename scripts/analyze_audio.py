#!/usr/bin/env python3
"""Quantitative audio analysis for benchmarking.

Measures tempo, key/mode, brightness, loudness, dynamics, onset density,
harmonic/percussive balance and stereo width. Prints JSON.
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np
import librosa
import soundfile as sf
import pyloudnorm as pyln

MAJ = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
MIN = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def detect_key(chroma):
    best = (-2, 0, "C")
    for root in range(12):
        for prof, mode in ((MAJ, "major"), (MIN, "minor")):
            r = np.roll(prof, root)
            corr = np.corrcoef(chroma, r)[0, 1]
            if corr > best[0]:
                best = (corr, root, mode)
    return NAMES[best[1]], best[2], round(float(best[0]), 3)


def analyze(path):
    y, sr = librosa.load(path, sr=22050, mono=True)
    dur = len(y) / sr

    tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
    tempo = float(np.atleast_1d(tempo)[0])

    chroma = librosa.feature.chroma_cqt(y=y, sr=sr).mean(axis=1)
    key, mode, key_conf = detect_key(chroma)

    centroid = float(np.mean(librosa.feature.spectral_centroid(y=y, sr=sr)))
    rolloff = float(np.mean(librosa.feature.spectral_rolloff(y=y, sr=sr, roll_percent=0.85)))
    flatness = float(np.mean(librosa.feature.spectral_flatness(y=y)))

    rms = librosa.feature.rms(y=y)[0]
    rms_db = 20 * np.log10(np.maximum(rms, 1e-8))

    onsets = librosa.onset.onset_detect(y=y, sr=sr, units="time")
    onset_rate = len(onsets) / dur

    D = librosa.stft(y)
    H, P = librosa.decompose.hpss(D)
    eH = float(np.sum(np.abs(H) ** 2))
    eP = float(np.sum(np.abs(P) ** 2))
    eT = eH + eP + 1e-12
    harmonic_ratio = eH / eT

    # stereo + loudness at native rate
    ys, sr2 = sf.read(path, always_2d=True)
    if ys.shape[1] > 1:
        mid = (ys[:, 0] + ys[:, 1]) / 2
        side = (ys[:, 0] - ys[:, 1]) / 2
        width = float(np.sqrt(np.mean(side ** 2)) / (np.sqrt(np.mean(mid ** 2)) + 1e-9))
        mono = ys.mean(axis=1)
    else:
        width = 0.0
        mono = ys[:, 0]
    meter = pyln.Meter(sr2)
    lufs_stereo = float(meter.integrated_loudness(ys))
    lufs_mono = float(meter.integrated_loudness(mono))
    peak = float(20 * math.log10(max(1e-9, np.max(np.abs(ys)))))

    return {
        "duration": round(dur, 2),
        "tempo_bpm": round(tempo, 1),
        "key": key,
        "mode": mode,
        "key_confidence": key_conf,
        "centroid_hz": round(centroid, 1),
        "rolloff85_hz": round(rolloff, 1),
        "flatness": round(flatness, 5),
        "rms_db_mean": round(float(np.mean(rms_db)), 1),
        "rms_db_std": round(float(np.std(rms_db)), 1),
        "onset_rate_per_s": round(onset_rate, 2),
        "harmonic_ratio": round(harmonic_ratio, 3),
        "lufs_stereo": round(lufs_stereo, 1),
        "lufs_mono": round(lufs_mono, 1),
        "mono_loss_db": round(lufs_mono - lufs_stereo, 1),
        "peak_dbfs": round(peak, 1),
        "stereo_width": round(width, 3),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--json", default=None)
    args = ap.parse_args()
    res = analyze(args.path)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    if args.json:
        Path(args.json).write_text(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
