#!/usr/bin/env python3
"""Generate a 1280x720 YouTube thumbnail in the Lullaby Moon style.

Deep night gradient, soft moon glow, sparse stars, a large warm title, an
English subtitle, a gold duration badge, and a small identity line.
"""
import argparse
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
IMG_DIR = ROOT / "images"

W, H = 1280, 720
IDENTITY = "lullabymoon"

KO_BOLD = "/home/lucky/.local/share/fonts/NanumGothic-Bold.ttf"
KO_REG = "/home/lucky/.local/share/fonts/NanumGothic-Regular.ttf"
LATIN = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

TOP = (10, 15, 30)
BOTTOM = (22, 11, 42)
WARM = (245, 239, 224)
GOLD = (201, 168, 106)
MUTED = (154, 154, 154)


def _font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def _fit(draw, text, path, start, maxw):
    size = start
    while size > 20:
        font = _font(path, size)
        if draw.textbbox((0, 0), text, font=font)[2] <= maxw:
            return font
        size -= 4
    return _font(path, 20)


def _spaced(draw, text, font, fill, tracking, cx, y):
    widths = [draw.textlength(ch, font=font) for ch in text]
    total = sum(widths) + tracking * (len(text) - 1)
    x = cx - total / 2
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=font, fill=fill)
        x += w + tracking


def _gradient():
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        d.line([(0, y), (W, y)],
               fill=tuple(int(TOP[i] * (1 - t) + BOTTOM[i] * t) for i in range(3)))
    return img


def _moon(img, cx, cy, r):
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for rr in range(r * 4, r, -8):
        a = int(55 * (1 - (rr - r) / (r * 3)))
        gd.ellipse([cx - rr, cy - rr, cx + rr, cy + rr],
                   fill=(255, 244, 214, max(0, a)))
    gd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 250, 232, 255))
    glow = glow.filter(ImageFilter.GaussianBlur(12))
    return Image.alpha_composite(img.convert("RGBA"), glow)


def make_thumbnail(out_path, main="포근한 자장가", sub="Cozy Piano Lullabies",
                   badge="60분 통잠", identity=IDENTITY, seed=1):
    rng = random.Random(seed)
    img = _gradient()
    img = _moon(img, W - 210, 150, 62)

    sd = ImageDraw.Draw(img)
    for _ in range(90):
        x, y = rng.randint(0, W), rng.randint(0, H // 2)
        r = rng.choice([1, 1, 2])
        sd.ellipse([x - r, y - r, x + r, y + r],
                   fill=(255, 255, 255, rng.randint(50, 150)))

    d = ImageDraw.Draw(img)

    # main title
    ft = _fit(d, main, KO_BOLD, 132, 1080)
    bbox = d.textbbox((0, 0), main, font=ft)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx, ty = (W - tw) / 2 - bbox[0], 230
    d.text((tx, ty), main, font=ft, fill=WARM,
           stroke_width=3, stroke_fill=(8, 10, 20))

    # english subtitle
    fs = _fit(d, sub, KO_REG, 48, 1000)
    sb = d.textbbox((0, 0), sub, font=fs)
    d.text(((W - (sb[2] - sb[0])) / 2, 400), sub, font=fs, fill=(196, 200, 214))

    # gold badge
    fb = _font(KO_BOLD, 40)
    bb = d.textbbox((0, 0), badge, font=fb)
    bw, bh = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = 34, 16
    bx = (W - (bw + pad_x * 2)) / 2
    by = 480
    d.rounded_rectangle([bx, by, bx + bw + pad_x * 2, by + bh + pad_y * 2],
                        radius=(bh + pad_y * 2) // 2, fill=GOLD)
    d.text((bx + pad_x - bb[0], by + pad_y - bb[1]), badge, font=fb,
           fill=(20, 16, 8))

    # identity
    fi = _font(LATIN, 26)
    _spaced(d, identity, fi, MUTED, 10, W / 2, 640)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out_path, "PNG", optimize=True)
    print(f"[thumbnail] {out_path}  ({out_path.stat().st_size // 1024} KB)")
    return out_path


def main():
    ap = argparse.ArgumentParser(description="Generate a Lullaby Moon thumbnail")
    ap.add_argument("--out", default=str(IMG_DIR / "thumb_v3.png"))
    ap.add_argument("--main", default="포근한 자장가")
    ap.add_argument("--sub", default="Cozy Piano Lullabies")
    ap.add_argument("--badge", default="60분 통잠")
    ap.add_argument("--identity", default=IDENTITY)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()
    make_thumbnail(args.out, args.main, args.sub, args.badge, args.identity, args.seed)


if __name__ == "__main__":
    main()
