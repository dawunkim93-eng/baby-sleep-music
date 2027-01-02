#!/usr/bin/env python3
"""Synthesize a pure low sine drone from a pad MIDI (no GM instrument).

The pad has only low sine energy, so mixing it under the piano lowers the
spectral centroid (warmer) instead of adding brightness. Output is normalized
to a peak of 0.9; render_track scales it relative to the piano.
"""
import argparse
import math

import numpy as np
import soundfile as sf
import mido


def parse_notes(path):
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
                    notes.append((st, abs_tick, msg.note, 40))
    sec = tempo / 1e6 / tpb
    return [(s * sec, e * sec, n, v) for s, e, n, v in notes]


def synth(pad_midi, out, duration, sr=44100, attack=1.5, release=2.0):
    notes = parse_notes(pad_midi)
    total = int(math.ceil(duration * sr))
    L = np.zeros(total, np.float64)
    R = np.zeros(total, np.float64)
    for i, (st, en, note, vel) in enumerate(notes):
        dur = en - st
        if dur <= 0.05:
            continue
        s = int(st * sr)
        n = min(int(dur * sr), total - s)
        if n <= 0:
            continue
        t = np.arange(n) / sr
        freq = 440.0 * 2 ** ((note - 69) / 12.0)
        env = np.minimum(1.0, t / attack) * np.minimum(1.0, (dur - t) / release)
        env = np.clip(env, 0, 1)
        env = env * env * (3 - 2 * env)
        wave = 0.5 * (np.sin(2 * math.pi * freq * 1.0007 * t)
                      + np.sin(2 * math.pi * freq * 0.9993 * t))
        sig = wave * env * (vel / 127.0)
        pan = 0.5 + 0.12 * math.sin(i * 1.7)
        L[s:s + n] += sig * (1 - pan)
        R[s:s + n] += sig * pan
    peak = max(np.max(np.abs(L)), np.max(np.abs(R)), 1e-9)
    scale = 0.9 / peak
    out_arr = np.stack([L, R], axis=1) * scale
    sf.write(out, out_arr, sr, subtype="PCM_16")
    print(f"[pad] {out}  {len(notes)} notes  {duration:.1f}s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pad_midi")
    ap.add_argument("--duration", type=float, required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    synth(args.pad_midi, args.out, args.duration)


if __name__ == "__main__":
    main()
