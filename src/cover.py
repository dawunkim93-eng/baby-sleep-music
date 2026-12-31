#!/usr/bin/env python3
"""Generate a 1920x1080 cover: pure black background with a single small
identity line at the bottom center."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
IMG_DIR = ROOT / "images"

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]

W, H = 1920, 1080
IDENTITY = "lullabymoon"


def _font(size, bold=False):
    path = FONT_CANDIDATES[1] if bold else FONT_CANDIDATES[0]
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def _spaced_text(draw, text, font, fill, tracking, cx, y):
    widths = [draw.textlength(ch, font=font) for ch in text]
    total = sum(widths) + tracking * (len(text) - 1)
    x = cx - total / 2
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=font, fill=fill)
        x += w + tracking


def make_cover(out_path, text=IDENTITY, size=38, color=(154, 154, 154),
               tracking=8, bottom_margin=80):
    img = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(img)
    font = _font(size)
    bbox = font.getbbox(text)
    text_h = bbox[3] - bbox[1]
    y = H - bottom_margin - text_h - bbox[1]
    _spaced_text(d, text, font, color, tracking, W / 2, y)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")
    print(f"[cover] {out_path}")
    return out_path


def main():
    ap = argparse.ArgumentParser(description="Generate a minimal black cover")
    ap.add_argument("--text", default=IDENTITY)
    ap.add_argument("--out", default=str(IMG_DIR / f"{IDENTITY}.png"))
    ap.add_argument("--size", type=int, default=38)
    args = ap.parse_args()
    make_cover(args.out, args.text, args.size)


if __name__ == "__main__":
    main()
