#!/usr/bin/env python3
"""Style A ('keyboard blanket') thumbnail per docs/DESIGN_GUIDE.md.

3840x2160 output. Starry-night theme: navy background, big star, keyboard
blanket with a coral ribbon, sleeping lamb + baby, Bagel Fat One title and
Jua top line.
"""
import argparse
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "images" / "pogunpiano"
SHEET = IMG / "character_sheet.png"
FONTS = Path.home() / ".local/share/fonts"

S = 3
W, H = 1280 * S, 720 * S
BG = (38, 50, 107)        # #26326B
INK = (255, 243, 221)     # #FFF3DD
WHITE_KEY = (255, 243, 221)
BLACK_KEY = (74, 47, 36)
RIBBON = (255, 131, 115)
STITCH = (255, 217, 207)
STAR = (255, 209, 92)
SHEET_BG = (191, 224, 245)


def cut(cx, cy, hw, hh, tol=24):
    sheet = Image.open(SHEET).convert("RGB")
    crop = sheet.crop((cx - hw, cy - hh, cx + hw, cy + hh)).convert("RGBA")
    arr = np.asarray(crop).astype(np.float32)
    d = np.sqrt(((arr[..., :3] - np.array(SHEET_BG, np.float32)) ** 2).sum(axis=2))
    alpha = np.clip((d - tol) / (tol * 0.8), 0, 1)
    arr[..., 3] = alpha * 255
    out = Image.fromarray(arr.astype(np.uint8))
    ys, xs = np.where(alpha > 0.1)
    if len(xs):
        out = out.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    return out


def star_points(cx, cy, r, n=5):
    pts = []
    for i in range(n * 2):
        ang = -math.pi / 2 + i * math.pi / n
        rr = r if i % 2 == 0 else r * 0.42
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    return pts


def make(text1, text2, top, out_path):
    canvas = Image.new("RGBA", (W, H), BG + (255,))

    # big star behind characters
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.polygon(star_points(1000 * S, 300 * S, 280 * S), fill=STAR + (60,))
    layer = layer.filter(ImageFilter.GaussianBlur(6 * S))
    canvas = Image.alpha_composite(canvas, layer)

    # keyboard blanket
    d = ImageDraw.Draw(canvas)
    ktop = 560 * S
    n_white = 16
    kw = W / n_white
    for i in range(n_white):
        x0 = i * kw
        d.rectangle([x0 + 2, ktop, x0 + kw - 2, H], fill=WHITE_KEY)
    for i in range(1, n_white):
        x = i * kw
        bw = kw * 0.58
        bh = (H - ktop) * 0.62
        d.rectangle([x - bw / 2, ktop, x + bw / 2, ktop + bh], fill=BLACK_KEY)

    # characters (lamb + baby) on the right
    lamb = cut(330, 330, 290, 250)
    baby = cut(1430, 250, 200, 190)
    lamb = lamb.resize((int(lamb.width * 0.95), int(lamb.height * 0.95)), Image.LANCZOS)
    baby = baby.resize((int(baby.width * 0.92), int(baby.height * 0.92)), Image.LANCZOS)
    canvas.alpha_composite(lamb, (int(868 * S - lamb.width / 2), int(390 * S - lamb.height / 2)))
    canvas.alpha_composite(baby, (int(1130 * S - baby.width / 2), int(462 * S - baby.height / 2)))

    # coral ribbon over the keyboard top (covers lower bodies = blanket)
    rib = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rib)
    base = ktop - 10 * S
    amp = 14 * S
    thick = 54 * S
    top_pts, bot_pts = [], []
    for x in range(-10, W + 11, 6):
        yt = base + amp * math.sin(x / (140 * S))
        top_pts.append((x, yt))
        bot_pts.append((x, yt + thick))
    rd.polygon(top_pts + bot_pts[::-1], fill=RIBBON + (255,))
    for i in range(0, len(top_pts) - 1, 2):
        rd.line([top_pts[i], top_pts[i + 1]], fill=STITCH, width=int(2.5 * S))
    canvas = Image.alpha_composite(canvas, rib)

    # text
    d = ImageDraw.Draw(canvas)
    try:
        ftop = ImageFont.truetype(str(FONTS / "Jua-Regular.ttf"), 60 * S)
        ftitle = ImageFont.truetype(str(FONTS / "BagelFatOne-Regular.ttf"), 204 * S)
    except OSError:
        ftop = ftitle = ImageFont.load_default()

    def draw_top(txt, x, y):
        d.text((x + 3 * S, y + 3 * S), txt, font=ftop, fill=(20, 26, 60))
        d.text((x, y), txt, font=ftop, fill=INK)

    def draw_title(txt, x, y):
        d.text((x + 4 * S, y + 4 * S), txt, font=ftitle, fill=(20, 26, 60))
        d.text((x, y), txt, font=ftitle, fill=INK)

    draw_top(top, 60 * S, 34 * S)
    draw_title(text1, 60 * S, 120 * S)
    draw_title(text2, 60 * S, 330 * S)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out_path, "PNG", optimize=True)
    print(f"[lamb] {out_path}  {W}x{H}  ({out_path.stat().st_size // 1024} KB)")
    return out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--title1", default="별빛")
    ap.add_argument("--title2", default="자장가")
    ap.add_argument("--top", default="3시간 아기 수면 피아노")
    ap.add_argument("--out", default=str(IMG / "thumb_starry-night.png"))
    args = ap.parse_args()
    make(args.title1, args.title2, args.top, args.out)


if __name__ == "__main__":
    main()
