#!/usr/bin/env python3
"""Generate clean 1280x720 Lullaby Moon thumbnails (Pretendard, minimal).

Two layouts:
  A - centered minimal
  B - editorial, left-aligned
No stars, minimal glow, thin gold hairline.
"""
import argparse
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
IMG_DIR = ROOT / "images"

W, H = 1280, 720
IDENTITY = "lullabymoon"

FONT_DIR = Path.home() / ".local/share/fonts/Pretendard"
SEMI = str(FONT_DIR / "Pretendard-SemiBold.otf")
REG = str(FONT_DIR / "Pretendard-Regular.otf")
LIGHT = str(FONT_DIR / "Pretendard-Light.otf")

BG_TOP = (10, 10, 12)
BG_BOT = (17, 17, 24)
WARM = (242, 236, 224)
GOLD = (201, 168, 106)
MUTED = (150, 150, 162)


def _font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def _text_w(draw, text, font, tracking):
    widths = [draw.textlength(ch, font=font) for ch in text]
    return sum(widths) + tracking * (len(text) - 1), widths


def _tracked(draw, text, font, fill, tracking, x, y, align="left"):
    total, widths = _text_w(draw, text, font, tracking)
    if align == "center":
        x -= total / 2
    elif align == "right":
        x -= total
    bbox = draw.textbbox((0, 0), text, font=font)
    y -= bbox[1]
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=font, fill=fill)
        x += w + tracking


def _fit(draw, text, path, start, maxw, tracking):
    size = start
    while size > 24:
        font = _font(path, size)
        total, _ = _text_w(draw, text, font, tracking)
        if total <= maxw:
            return font
        size -= 2
    return _font(path, 24)


def _background():
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        d.line([(0, y), (W, y)],
               fill=tuple(int(BG_TOP[i] * (1 - t) + BG_BOT[i] * t) for i in range(3)))
    return img


def _moon(img, cx, cy, r):
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    for rr in range(r * 3, r, -3):
        a = int(16 * (1 - (rr - r) / (r * 2)))
        g.ellipse([cx - rr, cy - rr, cx + rr, cy + rr],
                  fill=(255, 246, 226, max(0, a)))
    glow = glow.filter(ImageFilter.GaussianBlur(12))
    img = Image.alpha_composite(img.convert("RGBA"), glow)
    d = ImageDraw.Draw(img)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(252, 246, 230, 235))
    return img


def _hairline(d, x, y, width, color=GOLD):
    d.line([(x, y), (x + width, y)], fill=color, width=2)


def layout_a(draw, main, sub, badge, identity):
    _tracked(draw, main, _fit(draw, main, SEMI, 96, 1000, 10),
             WARM, 10, W / 2, 258, "center")
    _hairline(draw, W / 2 - 60, 402, 120)
    _tracked(draw, sub.upper(), _font(REG, 22), MUTED, 6, W / 2, 430, "center")
    _tracked(draw, badge.upper(), _font(REG, 26), GOLD, 4, W / 2, 498, "center")
    _tracked(draw, identity, _font(LIGHT, 18), (120, 120, 132), 8,
             W / 2, 648, "center")


def layout_b(draw, main, sub, badge, identity):
    x = 96
    _tracked(draw, main, _fit(draw, main, SEMI, 104, 1000, 6),
             WARM, 6, x, 220, "left")
    _hairline(draw, x, 384, 160)
    _tracked(draw, sub.upper(), _font(REG, 22), MUTED, 6, x, 412, "left")
    _tracked(draw, badge.upper(), _font(REG, 28), GOLD, 4, x, 596, "left")
    _tracked(draw, identity, _font(LIGHT, 18), (120, 120, 132), 8,
             W - 96, 640, "right")


def make_thumbnail(out_path, layout="A", main="포근한 자장가",
                   sub="COZY PIANO LULLABIES", badge="60 MIN",
                   identity=IDENTITY):
    img = _background()
    if layout.upper() == "A":
        img = _moon(img, W / 2, 150, 30)
    else:
        img = _moon(img, W - 150, 140, 30)
    d = ImageDraw.Draw(img)
    if layout.upper() == "A":
        layout_a(d, main, sub, badge, identity)
    else:
        layout_b(d, main, sub, badge, identity)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out_path, "PNG", optimize=True)
    print(f"[thumbnail] {out_path}  ({out_path.stat().st_size // 1024} KB)")
    return out_path


def main():
    ap = argparse.ArgumentParser(description="Generate clean thumbnails")
    ap.add_argument("--layout", choices=["A", "B"], default="A")
    ap.add_argument("--out", default=None)
    ap.add_argument("--main", default="포근한 자장가")
    ap.add_argument("--sub", default="COZY PIANO LULLABIES")
    ap.add_argument("--badge", default="60 MIN")
    ap.add_argument("--identity", default=IDENTITY)
    args = ap.parse_args()
    out = args.out or str(IMG_DIR / f"thumb_v3_{args.layout}.png")
    make_thumbnail(out, args.layout, args.main, args.sub, args.badge, args.identity)


if __name__ == "__main__":
    main()
