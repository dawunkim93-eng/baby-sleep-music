# baby-sleep-music

Procedural baby-sleep piano music and 1-hour YouTube videos, generated entirely
on CPU. Each track is written as MIDI, rendered with FluidSynth and a SoundFont,
then looped into a 60-minute 1080p video with a minimal black cover.

## Download

Latest 60-minute video:
[v2 — Cozy Lullaby Moon (60min)](https://github.com/dawunkim93-eng/baby-sleep-music/releases/download/v2/lullaby_felt_01_60min.mp4)

## Features

- 5 musical presets that map a text prompt to tempo, key, chord progression,
  register and articulation
- Warm "cozy" mood rules (major keys, mid register, 6/8 rocking, consonant
  melodies) enforced by an automatic validator
- Seamless, loopable arrangements (the last chord resolves into the first)
- CPU-only pipeline: no GPU required
- Minimal pure-black cover with a single identity line (`lullabymoon`)
- One-command batch generation of videos ready for YouTube

See [docs/MOOD_GUIDELINES.md](docs/MOOD_GUIDELINES.md) for the full mood rules.

## Presets

| preset | tempo | key | pattern | character |
|---|---|---|---|---|
| `lullaby_felt` | 64 | C major | rocking | soft felt-piano 6/8 lullaby |
| `musicbox` | 66 | C major | arpeggio | delicate music-box arpeggios |
| `minimal_sparse` | 60 | D major | sparse | airy, spacious piano |
| `piano_strings` | 64 | F major | rocking | warm 6/8 piano |
| `lullaby_warm` | 62 | C major | rocking | cozy, gentle rocking |

## Requirements

- Python 3.11+ (tested with [uv](https://github.com/astral-sh/uv))
- [FluidSynth](https://www.fluidsynth.org/) (`apt install fluidsynth`)
- `ffmpeg`
- A General MIDI SoundFont (`.sf2`), e.g. `TimGM6mb.sf2` or
  Salamander Grand Piano

## Setup

```bash
uv venv --python 3.13 venv
uv pip install --python venv/bin/python midiutil pillow mido
```

Put a piano `.sf2` in `soundfonts/` to use it (otherwise a system SoundFont is
used automatically).

## Usage

```bash
# list presets
venv/bin/python src/compose.py --list

# one 60-minute video
venv/bin/python src/batch.py --preset lullaby_felt --count 1 --seed-start 1

# produce several variations
venv/bin/python src/batch.py --preset musicbox --count 3 --seed-start 1

# audio only (skip the video encoding)
venv/bin/python src/batch.py --preset piano_strings --count 1 --skip-video
```

Generated files:

- `midi/` – MIDI source
- `wav/` – rendered audio
- `images/` – cover art
- `output/` – final `*_60min.mp4`

## Project layout

```
src/
  compose.py     # preset -> MIDI (loopable)
  render.py      # MIDI -> WAV via FluidSynth
  cover.py       # black cover with identity line
  make_video.py  # loop WAV + cover -> 1-hour MP4
  validate.py    # mood-guideline checks (key/tempo/register/dissonance)
  batch.py       # orchestrates the whole pipeline
docs/
  MOOD_GUIDELINES.md
```

## Notes

- SoundFonts are not included. `TimGM6mb.sf2` is GPL; Salamander Grand Piano is
  CC-BY (attribute the source when redistributing).
- MIDI and rendered audio produced by this code are your own output.
- Verify your desired YouTube handle (e.g. `@lullabymoon`) is available before
  publishing.
