# baby-sleep-music

Procedural baby-sleep piano music and long YouTube videos. The main pipeline
arranges public-domain lullabies (written in ABC notation) into calm piano
pieces and builds each episode from **12 key/register/dynamics/rhythm
variations of four familiar tunes** (no original compositions), renders them
with the **Salamander Grand Piano** (Yamaha C5) through **sfizz**, and stitches
a crossfaded long medley with a minimal black cover.

## Download

Latest 60-minute medley:
[v3 — Lullaby Moon Medley](https://github.com/dawunkim93-eng/baby-sleep-music/releases/download/v3/lullabymoon_medley_60min.mp4)

## What it does

- **Arrangements** of public-domain lullabies: Twinkle, Brahms' Wiegenlied,
  Schubert's Wiegenlied, and the "Mozart" lullaby (Flies/Fleischmann)
- **Original compositions** from the 8-bar template (I I V I / IV I V I)
- Piano-only render with the Salamander Grand Piano (sfizz) + EQ master
- Crossfaded 60-minute medley, 1080p H.264/AAC, ready for YouTube

All bundled melodies are public domain, so the arrangements and recordings are
free to monetize.

## Requirements

- Python 3.11+ (tested with [uv](https://github.com/astral-sh/uv))
- [sfizz](https://github.com/sfztools/sfizz) (`sfizz_render`)
- [Salamander Grand Piano](https://github.com/sfzinstruments/SalamanderGrandPiano) (CC-BY)
- `ffmpeg`, `gh` (or `curl`) for setup
- Optional fallback: FluidSynth + a General MIDI SoundFont

## Setup

```bash
uv venv --python 3.13 venv
uv pip install --python venv/bin/python midiutil pillow mido
./scripts/setup_sfizz.sh        # builds sfizz_render + downloads Salamander
```

If sfizz is missing, `render.py` falls back to FluidSynth with
`MuseScore_General_Full.sf2` or `FluidR3_GM.sf2`.

## Usage

```bash
# inspect / validate an ABC score (bar lengths)
venv/bin/python src/abclib.py tunes/brahms.abc

# arrange a lullaby to MIDI (melody + generated accompaniment)
venv/bin/python src/arrange.py tunes/brahms.abc --reps 2

# generate an original lullaby from the template
venv/bin/python src/original.py --seed 1 --tempo 66 --reps 4

# render a MIDI with Salamander (sfizz)
venv/bin/python src/render.py midi/brahms_arr.mid --out wav/render/brahms.wav

# build a 60-minute crossfaded medley
venv/bin/python src/medley.py wav/render/twinkle_arr.wav wav/render/original_01.wav \
  wav/render/brahms_arr.wav wav/render/original_02.wav \
  --out output/medley.wav --minutes 60 --xfade 2.5

# make the cover (writes images/pogunpiano.png)
venv/bin/python src/cover.py

# make the video (EQ + fades + loudness normalisation)
venv/bin/python src/make_video.py output/medley.wav images/pogunpiano.png \
  --out output/pogunpiano_medley_60min.mp4 --minutes 60
```

## Project layout

```
src/
  abclib.py      # ABC subset parser + bar validation
  chords.py      # chord-symbol parser (C, G7, C/E ...)
  arrange.py     # melody + accompaniment -> MIDI
  original.py    # template-based original composition
  render.py      # MIDI -> WAV (sfizz/Salamander, FluidSynth fallback)
  medley.py      # crossfaded long medley
  make_video.py  # medley + cover -> 1-hour MP4
  compose.py     # older preset-based generator
  cover.py       # minimal black cover with identity line
  validate.py    # mood/consonance checks
  nightsky.py    # procedural realistic night-sky thumbnail background
  thumbnail.py   # clean Pretendard thumbnail layouts
  avatar.py      # cute sleeping-crescent channel avatar
  themes.py      # 8-week theme rotation metadata
  theme_thumb.py # themed thumbnail (sky + mascot + title)
  lamb_thumb.py  # style A thumbnail from docs/DESIGN_GUIDE.md (lamb + baby)
tunes/           # public-domain scores in ABC
content/         # per-video thumbnail + description + meta
scripts/setup_sfizz.sh
docs/MOOD_GUIDELINES.md
docs/UPLOAD_COPY.md
docs/THEMES.md
docs/DESIGN_GUIDE.md
```

## Notes

- `sfizz_render` must be called with `--use-eot`, otherwise it renders a very
  long tail instead of stopping at the end of the MIDI.
- Salamander Grand Piano samples are not included in this repo (716 MB). The
  setup script downloads them to `~/sfz/`.
- See [docs/MOOD_GUIDELINES.md](docs/MOOD_GUIDELINES.md) for the calm-mood rules.
- See [docs/UPLOAD_COPY.md](docs/UPLOAD_COPY.md) for YouTube description templates.
- See [docs/DESIGN_GUIDE.md](docs/DESIGN_GUIDE.md) for the character, style and theme rules (Korean).
