#!/usr/bin/env python3
"""Composition templates for original lullabies.

Different progressions, meters, keys and rhythms so generated pieces are not
near-identical (the CENS fingerprint test showed the old single template made
all tracks ~0.99 similar).
"""
TEMPLATES = [
    {"name": "warm", "progression": ["C", "C", "G7", "C", "F", "C", "G7", "C"],
     "meter": "3/4", "key_shift": 0, "tempo": 66},
    {"name": "doowop", "progression": ["C", "Am", "F", "G7", "C", "Am", "F", "G7"],
     "meter": "4/4", "key_shift": -2, "tempo": 70},
    {"name": "canon", "progression": ["C", "G7", "Am", "Em", "F", "C", "F", "G7"],
     "meter": "4/4", "key_shift": 2, "tempo": 68},
    {"name": "folk", "progression": ["C", "Am", "Dm", "G7", "C", "Am", "F", "G7"],
     "meter": "6/8", "key_shift": -5, "tempo": 62},
    {"name": "modal", "progression": ["C", "F", "G", "C", "Am", "F", "G", "C"],
     "meter": "3/4", "key_shift": 5, "tempo": 64},
    {"name": "gentle", "progression": ["C", "Em", "F", "G7", "C", "Em", "Dm", "G7"],
     "meter": "4/4", "key_shift": -7, "tempo": 66},
    {"name": "lull", "progression": ["C", "F", "C", "G7", "C", "F", "G7", "C"],
     "meter": "6/8", "key_shift": 3, "tempo": 60},
    {"name": "dream", "progression": ["Am", "F", "C", "G7", "Am", "F", "C", "G7"],
     "meter": "3/4", "key_shift": 7, "tempo": 64},
]

RHYTHMS = {
    3: [
        [(0.0, 1.0), (1.0, 1.0), (2.0, 1.0)],
        [(0.0, 2.0), (2.0, 1.0)],
        [(0.0, 1.5), (1.5, 1.5)],
        [(0.0, 1.0), (1.0, 0.5), (1.5, 0.5), (2.0, 1.0)],
    ],
    4: [
        [(0.0, 1.0), (1.0, 1.0), (2.0, 1.0), (3.0, 1.0)],
        [(0.0, 2.0), (2.0, 2.0)],
        [(0.0, 1.5), (2.0, 1.0), (3.0, 1.0)],
        [(0.0, 1.0), (1.0, 0.5), (1.5, 0.5), (2.0, 2.0)],
    ],
}


def bar_beats(meter):
    num, den = meter.split("/")
    return int(num) / int(den) * 4


def template(index):
    return TEMPLATES[index % len(TEMPLATES)]
