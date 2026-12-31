# baby-sleep-music

Procedural baby-sleep piano music and 1-hour YouTube videos, generated entirely
on CPU. Each track is written as MIDI, rendered with FluidSynth and a SoundFont,
then looped into a 60-minute 1080p video with a minimal black cover.

## Download

Latest 60-minute video:
[v1 — Lullaby Moon (60min)](https://github.com/dawunkim93-eng/baby-sleep-music/releases/download/v1/lullaby_felt_01_60min.mp4)

## Features

- 4 musical presets that map a text prompt to tempo, key, chord progression,
  register and articulation
- Seamless, loopable arrangements (the last chord resolves into the first)
- CPU-only pipeline: no GPU required
- Minimal pure-black cover with a single identity line (`lullabymoon`)
- One-command batch generation of videos ready for YouTube

## Presets

| preset | tempo | key | character |
|---|---|---|---|
| `lullaby_felt` | 55 | A minor | soft felt-piano chords + melody |
| `musicbox` | 58 | C major | high music-box arpeggios |
| `minimal_sparse` | 50 | D minor | sparse long tones |
| `piano_strings` | 60 | F major | warm block chords + melody |

## Requirements

- Python 3.11+ (tested with [uv](https://github.com/astral-sh/uv))
- [FluidSynth](https://www.fluidsynth.org/) (`apt install fluidsynth`)
- `ffmpeg`
- A General MIDI SoundFont (`.sf2`), e.g. `TimGM6mb.sf2` or
  Salamander Grand Piano

## Setup

```bash
uv venv --python 3.13 venv
uv pip install --python venv/bin/python midiutil pillow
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
  batch.py       # orchestrates the whole pipeline
```

## Notes

- SoundFonts are not included. `TimGM6mb.sf2` is GPL; Salamander Grand Piano is
  CC-BY (attribute the source when redistributing).
- MIDI and rendered audio produced by this code are your own output.
- Verify your desired YouTube handle (e.g. `@lullabymoon`) is available before
  publishing.
