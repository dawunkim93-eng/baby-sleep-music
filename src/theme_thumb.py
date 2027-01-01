#!/usr/bin/env python3
"""Themed thumbnail with minimal text: the theme visual, a small mascot, and
only the 'lullabymoon' identity line."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import avatar
import nightsky
import themes

ROOT = Path(__file__).resolve().parent.parent
IMG_DIR = ROOT / "images"
FONT_LIGHT = str(Path.home() / ".local/share/fonts/Pretendard/Pretendard-Light.otf")
IDENTITY = "lullabymoon"


def _mascot(height=150):
    ch = avatar.draw_character(1600)
    bbox = ch.split()[-1].getbbox()
    ch = ch.crop(bbox)
    w = int(ch.width * height / ch.height)
    return ch.resize((w, height), Image.LANCZOS)


def make_theme_thumb(slug, out_path, size=(1280, 720)):
    t = themes.theme(slug)
    mx, my, mr = t["moon"]
    base = nightsky.make_nightsky(
        "/tmp/_theme_base.png", size, t["seed"], mx, my, mr,
        identity=None, return_image=True).convert("RGBA")

    m = _mascot(height=150)
    base.alpha_composite(m, (72, size[1] - 196))

    d = ImageDraw.Draw(base)
    try:
        fi = ImageFont.truetype(FONT_LIGHT, 19)
    except OSError:
        fi = ImageFont.load_default()
    tr = 10
    widths = [d.textlength(c, font=fi) for c in IDENTITY]
    total = sum(widths) + tr * (len(IDENTITY) - 1)
    ix = (size[0] - total) / 2
    iy = size[1] - 42
    for c, w in zip(IDENTITY, widths):
        d.text((ix + 1, iy + 1), c, font=fi, fill=(0, 0, 0))
        d.text((ix, iy), c, font=fi, fill=(160, 160, 172))
        ix += w + tr

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    base.convert("RGB").save(out_path, "PNG", optimize=True)
    print(f"[theme] {out_path}  ({out_path.stat().st_size // 1024} KB)")
    return out_path


def main():
    ap = argparse.ArgumentParser(description="Minimal themed thumbnail")
    ap.add_argument("--theme", default="starry-night")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    out = args.out or str(IMG_DIR / f"thumb_{args.theme}.png")
    make_theme_thumb(args.theme, out)


if __name__ == "__main__":
    main()
