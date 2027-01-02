#!/usr/bin/env python3
"""Compose a cute 'PogunPiano' thumbnail from the character sheet: the sleeping
lamb plus clouds/stars/notes, with a theme-name keyword.

Elements are cut out of images/pogunpiano/character_sheet.png using its light
blue background, so no SVG rasteriser is needed.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "images" / "pogunpiano"
SHEET = IMG / "character_sheet.png"
FONT_DIR = Path.home() / ".local/share/fonts/Pretendard"

BG = (191, 224, 245)      # #BFE0F5 sheet background
INK = (74, 47, 36)        # #4A2F24
MINT = (79, 168, 142)
GOLD = (255, 209, 92)
CREAM = (255, 246, 230)
W, H = 1280, 720


def cut(sheet, cx, cy, hw, hh, tol=24):
    crop = sheet.crop((cx - hw, cy - hh, cx + hw, cy + hh)).convert("RGBA")
    arr = np.asarray(crop).astype(np.float32)
    d = np.sqrt(((arr[..., :3] - np.array(BG, np.float32)) ** 2).sum(axis=2))
    alpha = np.clip((d - tol) / (tol * 0.8), 0, 1)
    arr[..., 3] = alpha * 255
    out = Image.fromarray(arr.astype(np.uint8))
    ys, xs = np.where(alpha > 0.1)
    if len(xs):
        out = out.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    return out


def paste(canvas, elem, cx, cy, height=None, width=None):
    if height:
        w = int(elem.width * height / elem.height)
        elem = elem.resize((w, height), Image.LANCZOS)
    elif width:
        h = int(elem.height * width / elem.width)
        elem = elem.resize((width, h), Image.LANCZOS)
    canvas.alpha_composite(elem, (int(cx - elem.width / 2), int(cy - elem.height / 2)))


def make(text, out_path):
    sheet = Image.open(SHEET).convert("RGB")

    lamb = cut(sheet, 330, 330, 290, 250)
    cloud = cut(sheet, 980, 770, 140, 100)
    star = cut(sheet, 760, 770, 70, 70)
    notes = cut(sheet, 520, 790, 110, 100)

    # background gradient
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    top, bot = (222, 240, 252), (183, 219, 243)
    for y in range(H):
        t = y / (H - 1)
        d.line([(0, y), (W, y)], fill=tuple(int(top[i] * (1 - t) + bot[i] * t) for i in range(3)))

    # soft cream hill
    hill = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hill)
    hd.ellipse([-260, 500, 1540, 980], fill=CREAM + (255,))
    img = Image.alpha_composite(img.convert("RGBA"), hill)
    canvas = img

    # moon glow (starry theme)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    mx, my, mr = 1090, 140, 54
    for r in range(mr * 3, mr, -4):
        a = int(30 * (1 - (r - mr) / (mr * 2)))
        gd.ellipse([mx - r, my - r, mx + r, my + r], fill=(255, 240, 200, max(0, a)))
    gd.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=(255, 246, 214, 255))
    glow = glow.filter(ImageFilter.GaussianBlur(8))
    canvas = Image.alpha_composite(canvas, glow)

    paste(canvas, cloud, 1010, 250, width=300)
    paste(canvas, notes, 660, 300, height=150)
    paste(canvas, star, 250, 220, height=70)
    paste(canvas, star, 860, 170, height=52)
    paste(canvas, star, 120, 430, height=44)
    paste(canvas, lamb, 430, 500, height=430)

    # small gold stars
    d = ImageDraw.Draw(canvas)
    for x, y, r in [(700, 120, 12), (930, 360, 10), (180, 300, 9), (1150, 400, 8)]:
        pts = [(x, y - r), (x + r * 0.3, y - r * 0.3), (x + r, y),
               (x + r * 0.3, y + r * 0.3), (x, y + r), (x - r * 0.3, y + r * 0.3),
               (x - r, y), (x - r * 0.3, y - r * 0.3)]
        d.polygon(pts, fill=GOLD)

    # keyword bubble
    try:
        fk = ImageFont.truetype(str(FONT_DIR / "Pretendard-SemiBold.otf"), 72)
        fb = ImageFont.truetype(str(FONT_DIR / "Pretendard-Light.otf"), 26)
    except OSError:
        fk = fb = ImageFont.load_default()
    bbox = d.textbbox((0, 0), text, font=fk)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    px, py = 84, 70
    pad = 26
    d.rounded_rectangle([px - pad, py - pad, px + tw + pad, py + th + pad * 1.4],
                        radius=34, fill=(255, 253, 248, 235))
    d.text((px - bbox[0], py - bbox[1]), text, font=fk, fill=INK)

    # brand
    brand = "PogunPiano"
    bb = d.textbbox((0, 0), brand, font=fb)
    d.text((W - 70 - (bb[2] - bb[0]), H - 56), brand, font=fb, fill=MINT)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out_path, "PNG", optimize=True)
    print(f"[lamb] {out_path}  ({out_path.stat().st_size // 1024} KB)  "
          f"lamb={lamb.size} cloud={cloud.size} star={star.size} notes={notes.size}")
    return out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", default="별빛 자장가")
    ap.add_argument("--out", default=str(IMG / "thumb_starry-night.png"))
    args = ap.parse_args()
    make(args.text, args.out)


if __name__ == "__main__":
    main()
