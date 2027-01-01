#!/usr/bin/env python3
"""Minimal ABC notation parser for the bundled public-domain lullabies.

Supported subset: headers (X,T,C,M,L,Q,K), notes A-G/a-g with accidentals
(^ _ =) and octave marks (' ,), durations (digits and /), rests (z/Z),
ties (-), broken rhythm (> <), chord symbols ("C"), grace notes ({}), and
barlines. Lyrics (w:) and comments (%) are ignored.

Produces a Tune with absolute-beat melody notes, chord events, and per-bar
duration sums used for validation.
"""
import re
from dataclasses import dataclass, field
from pathlib import Path

NOTE_BASE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
HEADER_RE = re.compile(r"^([A-Za-z]):\s*(.*)$")


@dataclass
class Tune:
    name: str
    meta: dict = field(default_factory=dict)
    notes: list = field(default_factory=list)      # (start_beat, dur_beat, midi)
    chords: list = field(default_factory=list)     # (start_beat, symbol)
    total_beats: float = 0.0
    bar_beats: float = 4.0
    bar_sums: list = field(default_factory=list)


def _midi(letter, accidental, octave):
    semi = NOTE_BASE[letter.upper()]
    base_oct = 5 if letter.islower() else 4
    return 12 * (base_oct + octave + 1) + semi + accidental


def _duration(s, i, unit):
    num = ""
    while i < len(s) and s[i].isdigit():
        num += s[i]
        i += 1
    slashes = 0
    while i < len(s) and s[i] == "/":
        slashes += 1
        i += 1
    mult = (int(num) if num else 1) * (0.5 ** slashes)
    return unit * mult, i


def _header_value(text, key, default=None):
    for line in text.splitlines():
        m = HEADER_RE.match(line.strip())
        if m and m.group(1) == key:
            return m.group(2).strip()
    return default


def _fraction(s, default):
    if not s:
        return default
    m = re.match(r"(\d+)\s*/\s*(\d+)", s)
    if not m:
        return default
    return int(m.group(1)) / int(m.group(2))


def parse_file(path):
    return parse(Path(path).read_text(encoding="utf-8"), name=Path(path).stem)


def parse(text, name="tune"):
    meta = {}
    music_lines = []
    in_music = False
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("%"):
            continue
        m = HEADER_RE.match(line)
        if m and not in_music:
            key, val = m.group(1), m.group(2).strip()
            meta[key] = val
            if key == "K":
                in_music = True
                rest = line.split(":", 1)[1].strip()
                # notes may follow the key on the same line
                if rest and rest[0] not in "ABCDEFGabcdefg":
                    pass
            continue
        if in_music:
            if line.lower().startswith("w:"):
                continue
            music_lines.append(line)

    music = " ".join(music_lines)

    meter = meta.get("M", "4/4")
    bar_beats = _fraction(meter, 1.0) * 4
    unit = _fraction(meta.get("L"), 0.5) * 4  # L in whole notes -> beats

    q = meta.get("Q", "")
    qm = re.match(r"(\d+)\s*/\s*(\d+)\s*=\s*(\d+)", q)
    if qm:
        frac = int(qm.group(1)) / int(qm.group(2))
        quarter_bpm = int(qm.group(3)) * frac * 4
    else:
        num = re.match(r"(\d+)", q)
        quarter_bpm = int(num.group(1)) if num else 70

    tune = Tune(name=name, meta=dict(meta), bar_beats=bar_beats)
    tune.meta["quarter_bpm"] = quarter_bpm
    tune.meta["unit_beats"] = unit

    notes = tune.notes
    chords = tune.chords
    bar_sums = tune.bar_sums

    i = 0
    t = 0.0
    seg = 0.0
    acc_bar = {}
    pending_acc = None
    next_factor = 1.0
    tie_pitch = None
    n = len(music)

    while i < n:
        c = music[i]
        if c.isspace():
            i += 1
            continue
        if c == "|":
            bar_sums.append(seg)
            seg = 0.0
            acc_bar.clear()
            i += 1
            while i < n and music[i] in "|:]":
                i += 1
            continue
        if c == '"':
            j = music.find('"', i + 1)
            if j == -1:
                break
            chords.append((t, music[i + 1:j].strip()))
            i = j + 1
            continue
        if c == "{":
            j = music.find("}", i + 1)
            if j == -1:
                break
            i = j + 1
            continue
        if c in "^_=":
            pending_acc = 1 if c == "^" else -1 if c == "_" else 0
            i += 1
            continue
        if c in "zZ":
            i += 1
            dur, i = _duration(music, i, unit)
            t += dur
            seg += dur
            continue
        if c.isalpha() and c.upper() in NOTE_BASE:
            letter = c
            i += 1
            octave = 0
            while i < n and music[i] == "'":
                octave += 1
                i += 1
            while i < n and music[i] == ",":
                octave -= 1
                i += 1
            dur, i = _duration(music, i, unit)
            dur *= next_factor
            next_factor = 1.0
            if i < n and music[i] in "<>":
                br = music[i]
                i += 1
                if br == ">":
                    dur *= 1.5
                    next_factor = 0.5
                else:
                    dur *= 0.5
                    next_factor = 1.5
            if pending_acc is not None:
                acc = pending_acc
                acc_bar[letter.upper()] = acc
                pending_acc = None
            else:
                acc = acc_bar.get(letter.upper(), 0)
            pitch = _midi(letter, acc, octave)
            if tie_pitch is not None and pitch == tie_pitch:
                st, d, p = notes[-1]
                notes[-1] = (st, d + dur, p)
                tie_pitch = None
            else:
                notes.append((t, dur, pitch))
            t += dur
            seg += dur
            if i < n and music[i] == "-":
                tie_pitch = pitch
                i += 1
            continue
        i += 1

    if seg > 0:
        bar_sums.append(seg)
    tune.total_beats = t
    return tune


def bar_report(tune):
    """Return (ok, first_bar_beats, anomalies). A short first bar is a pickup;
    a short last bar is allowed when pickup + last bar balances one bar."""
    sums = tune.bar_sums
    bad = []
    if not sums:
        return True, 0.0, bad
    first = sums[0]
    pickup = first < tune.bar_beats - 1e-6
    last = len(sums) - 1
    for idx, s in enumerate(sums):
        if abs(s - tune.bar_beats) < 1e-6:
            continue
        if idx == 0 and pickup:
            continue
        if idx == last and pickup and abs(first + s - tune.bar_beats) < 1e-6:
            continue
        bad.append((idx + 1, round(s, 4)))
    return (len(bad) == 0, first, bad)


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Parse an ABC lullaby")
    ap.add_argument("path")
    args = ap.parse_args()
    tune = parse_file(args.path)
    ok, first, bad = bar_report(tune)
    print(f"[abc] {tune.name}: {tune.meta.get('M')} bpm={tune.meta.get('quarter_bpm')}")
    print(f"  notes={len(tune.notes)} chords={len(tune.chords)} "
          f"beats={tune.total_beats:.2f} bars={len(tune.bar_sums)} "
          f"bar_beats={tune.bar_beats}")
    print(f"  first bar={first:.2f} {'(pickup)' if first < tune.bar_beats else ''}")
    if ok:
        print("  bar lengths OK")
    else:
        print(f"  BAR MISMATCH: {bad}")


if __name__ == "__main__":
    main()
