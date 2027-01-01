#!/usr/bin/env python3
"""Parse simple chord symbols used in the lullaby scores (C, F, G7, C7,
C/E, G7/D, Dm, Am ...) into pitch sets and bass notes."""
import re
from dataclasses import dataclass

PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

QUALITIES = {
    "": [0, 4, 7],
    "maj": [0, 4, 7],
    "M": [0, 4, 7],
    "m": [0, 3, 7],
    "min": [0, 3, 7],
    "7": [0, 4, 7, 10],
    "maj7": [0, 4, 7, 11],
    "M7": [0, 4, 7, 11],
    "m7": [0, 3, 7, 10],
    "min7": [0, 3, 7, 10],
    "dim": [0, 3, 6],
    "sus4": [0, 5, 7],
    "sus2": [0, 2, 7],
}

CHORD_RE = re.compile(
    r"^([A-Ga-g])([#b]?)(maj7|min7|m7|maj|min|dim|sus4|sus2|M7|M|m|7)?"
    r"(?:/([A-Ga-g])([#b]?))?$"
)


@dataclass
class Chord:
    symbol: str
    root_pc: int
    intervals: list
    bass_pc: int


def parse(symbol):
    s = symbol.strip()
    m = CHORD_RE.match(s)
    if not m:
        raise ValueError(f"unsupported chord symbol: {symbol!r}")
    letter, acc, quality, bass_letter, bass_acc = m.groups()
    root = PC[letter.upper()] + (1 if acc == "#" else -1 if acc == "b" else 0)
    root %= 12
    intervals = QUALITIES.get(quality or "", QUALITIES[""])
    if bass_letter:
        bass = PC[bass_letter.upper()] + (1 if bass_acc == "#" else -1 if bass_acc == "b" else 0)
        bass %= 12
    else:
        bass = root
    return Chord(s, root, intervals, bass)


def _nearest(pc, base):
    return base + (pc - base) % 12


def chord_pitches(symbol, base=60):
    """Chord tones as MIDI notes near the given base pitch."""
    c = parse(symbol)
    root = _nearest(c.root_pc, base)
    return [root + iv for iv in c.intervals]


def bass_pitch(symbol, base=48):
    c = parse(symbol)
    return _nearest(c.bass_pc, base)


def main():
    import sys
    for arg in sys.argv[1:] or ["C", "F", "G7", "C7", "C/E", "G7/D"]:
        c = parse(arg)
        print(f"{arg:6s} root={c.root_pc} bass={c.bass_pc} tones={chord_pitches(arg)} bass_note={bass_pitch(arg)}")


if __name__ == "__main__":
    main()
