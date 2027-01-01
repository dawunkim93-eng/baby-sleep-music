#!/usr/bin/env bash
# Build sfizz_render and download the Salamander Grand Piano (SFZ).
# Usage: ./scripts/setup_sfizz.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$ROOT/tools" "$HOME/sfz"

# 1) Salamander Grand Piano (sample library, CC-BY)
if [ ! -f "$HOME/sfz/SalamanderGrandPiano-master/Salamander Grand Piano V3.sfz" ]; then
  echo "[setup] downloading Salamander Grand Piano..."
  curl -L --retry 5 -o "$HOME/sfz/salamander.tar.gz" \
    https://codeload.github.com/sfzinstruments/SalamanderGrandPiano/tar.gz/refs/heads/master
  tar xzf "$HOME/sfz/salamander.tar.gz" -C "$HOME/sfz"
fi

# 2) sfizz_render (ARM64/x86_64 built from source)
if [ ! -x "$ROOT/tools/sfizz_render" ]; then
  echo "[setup] building sfizz_render..."
  sudo apt-get install -y build-essential cmake ninja-build
  TMP="$(mktemp -d)"
  cd "$TMP"
  curl -L --retry 5 -o sfizz.tar.gz \
    https://github.com/sfztools/sfizz/releases/download/1.2.3/sfizz-1.2.3.tar.gz
  tar xzf sfizz.tar.gz
  cd sfizz-1.2.3
  cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DSFIZZ_JACK=OFF -DSFIZZ_RENDER=ON -DSFIZZ_TESTS=OFF \
    -DSFIZZ_DEMOS=OFF -DENABLE_LTO=OFF
  cmake --build build -j"$(nproc)" --target sfizz_render
  cp build/library/bin/sfizz_render "$ROOT/tools/"
fi

echo "[setup] sfizz_render: $ROOT/tools/sfizz_render"
echo "[setup] Salamander:  $HOME/sfz/SalamanderGrandPiano-master/Salamander Grand Piano V3.sfz"
