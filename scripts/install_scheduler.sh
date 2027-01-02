#!/usr/bin/env bash
# Install and enable the PogunPiano twice-weekly generator (systemd user timer).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="$HOME/.config/systemd/user"
mkdir -p "$DEST"

cp "$ROOT/systemd/babysleep-gen.service" "$DEST/"
cp "$ROOT/systemd/babysleep-gen.timer" "$DEST/"

systemctl --user daemon-reload
systemctl --user enable --now babysleep-gen.timer
echo "--- timers ---"
systemctl --user list-timers babysleep-gen.timer --no-pager
