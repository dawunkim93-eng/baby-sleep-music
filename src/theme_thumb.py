#!/usr/bin/env python3
"""Compose a themed thumbnail: night-sky background + mascot + title text."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import avatar
import nightsky
import themes

ROOT = Path(__file__).resolve().parent.parent
IMG_DIR = ROOT / "images"
FONT_DIR = Path.home() / ".local/share/fonts/Pretendard"
SEMI = str(FONT_DIR / "Pretendard-SemiBold.otf")
REG = str(FONT_DIR / "Pretendard-Regular.otf")
LIGHT = str(FONT_DIR / "Pretendard-Light.otf")

WARM = (242, 236, 224)
GOLD = (201, 168, 106)
MUTED = (176, 180, 196)
IDENTITY = "lullabymoon"


def _font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def _fit(draw, text, path, start, maxw, tracking):
    size = start
    while size > 20:
        f = _font(path, size)
        total = sum(draw.textlength(c, font=f) for c in text) + tracking * (len(text) - 1)
        if total <= maxw:
            return f
        size -= 2
    return _font(path, 20)


def _tracked(draw, text, font, fill, tracking, x, y, shadow=True):
    if shadow:
        sx = x + 2
        for ch in text:
            draw.text((sx, y + 2), ch, font=font, fill=(0, 0, 0))
            sx += draw.textlength(ch, font=font) + tracking
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font) + tracking


def _mascot(height=210):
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
        identity=None, return_image=True)

    # mascot bottom-left
    m = _mascot(height=200)
    base.alpha_composite(m, (80, size[1] - 250)) if base.mode == "RGBA" else None
    if base.mode != "RGBA":
        base = base.convert("RGBA")
        base.alpha_composite(m, (80, size[1] - 250))

    d = ImageDraw.Draw(base)
    x = 92
    main = t["title_ko"]
    ft = _fit(d, main, SEMI, 96, 760, 6)
    _tracked(d, main, ft, WARM, 6, x, 150)
    _tracked(d, t["title_en"].upper(), _font(REG, 24), MUTED, 5, x, 288)
    # gold hairline + badge
    d.line([(x, 336), (x + 150, 336)], fill=GOLD, width=2)
    _tracked(d, t["badge"].upper(), _font(REG, 30), GOLD, 4, x, 356)

    # identity bottom center
    fi = _font(LIGHT, 19)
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
    ap = argparse.ArgumentParser(description="Themed thumbnail")
    ap.add_argument("--theme", default="starry-night")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    out = args.out or str(IMG_DIR / f"thumb_{args.theme}.png")
    make_theme_thumb(args.theme, out)


if __name__ == "__main__":
    main()
