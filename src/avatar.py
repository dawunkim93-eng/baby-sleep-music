#!/usr/bin/env python3
"""Generate the cute 'sleeping crescent moon' channel avatar and expose the
character on a transparent background for use in thumbnails."""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
IMG_DIR = ROOT / "images"

CREAM = (247, 233, 200)
CREAM_DARK = (214, 194, 150)
INK = (58, 50, 74)
BLUSH = (232, 150, 150)
NAVY = (70, 84, 150)
GOLD = (201, 168, 106)
POMPOM = (245, 236, 216)
STAR = (255, 240, 200)


def _circle_intersections(c1, r1, c2, r2):
    x1, y1 = c1
    x2, y2 = c2
    d = math.hypot(x2 - x1, y2 - y1)
    a = (r1 * r1 - r2 * r2 + d * d) / (2 * d)
    h = math.sqrt(max(0.0, r1 * r1 - a * a))
    xm = x1 + a * (x2 - x1) / d
    ym = y1 + a * (y2 - y1) / d
    return [(xm + h * (y2 - y1) / d, ym - h * (x2 - x1) / d),
            (xm - h * (y2 - y1) / d, ym + h * (x2 - x1) / d)]


def draw_character(C=1600):
    """Return an RGBA image (C x C) of the crescent-moon character."""
    cx, cy, R = C * 0.50, C * 0.53, C * 0.275
    ix, iy, ir = cx + C * 0.24, cy - C * 0.03, C * 0.255

    mask = Image.new("L", (C, C), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse([cx - R, cy - R, cx + R, cy + R], fill=255)
    md.ellipse([ix - ir, iy - ir, ix + ir, iy + ir], fill=0)

    moon = Image.new("RGBA", (C, C), (0, 0, 0, 0))
    moon.paste(Image.new("RGBA", (C, C), CREAM + (255,)), (0, 0), mask)

    # shading left->right
    arr = np.array(moon).astype(np.float32)
    gx = np.linspace(1.0, 0.74, C, dtype=np.float32)
    arr[..., :3] *= gx[None, :, None]
    moon = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

    d = ImageDraw.Draw(moon)
    # face on the thick part
    fx, fy = cx - C * 0.14, cy + C * 0.02
    ey = fy - C * 0.005
    eye_dx = C * 0.052
    ew, eh = C * 0.030, C * 0.024
    for ex in (fx - eye_dx, fx + eye_dx):
        d.arc([ex - ew, ey - eh, ex + ew, ey + eh], start=20, end=160,
              fill=INK, width=int(C * 0.010))
    # smile
    sw = C * 0.028
    d.arc([fx - sw, fy + C * 0.020, fx + sw, fy + C * 0.070],
          start=15, end=165, fill=INK, width=int(C * 0.008))
    # blush
    for ex in (fx - C * 0.085, fx + C * 0.085):
        d.ellipse([ex - C * 0.030, fy + C * 0.012, ex + C * 0.030, fy + C * 0.048],
                  fill=BLUSH + (110,))

    # nightcap on the top tip
    tips = _circle_intersections((cx, cy), R, (ix, iy), ir)
    tx, ty = min(tips, key=lambda p: p[1])
    base_y = ty + C * 0.015
    d.polygon([(tx - C * 0.075, base_y),
               (tx + C * 0.055, base_y),
               (tx - C * 0.015, ty - C * 0.15),
               (tx - C * 0.155, ty - C * 0.07)],
              fill=NAVY + (255,))
    # gold band
    d.line([(tx - C * 0.085, base_y + C * 0.004), (tx + C * 0.065, base_y + C * 0.004)],
           fill=GOLD, width=int(C * 0.014))
    # pompom
    pr = C * 0.030
    pxc, pyc = tx - C * 0.155, ty - C * 0.07
    d.ellipse([pxc - pr, pyc - pr, pxc + pr, pyc + pr], fill=POMPOM + (255,))

    # small star beside the moon
    sx, sy, sr = cx + C * 0.22, cy - C * 0.30, C * 0.020
    star = [(sx, sy - sr * 2.4), (sx + sr * 0.6, sy - sr * 0.6),
            (sx + sr * 2.4, sy), (sx + sr * 0.6, sy + sr * 0.6),
            (sx, sy + sr * 2.4), (sx - sr * 0.6, sy + sr * 0.6),
            (sx - sr * 2.4, sy), (sx - sr * 0.6, sy - sr * 0.6)]
    d.polygon(star, fill=STAR + (255,))

    return moon


def _background(C):
    y, x = np.mgrid[0:C, 0:C].astype(np.float32)
    d = np.sqrt((x - C / 2) ** 2 + (y - C / 2) ** 2) / (C * 0.72)
    d = np.clip(d, 0, 1)
    center = np.array([22, 30, 62], np.float32)
    edge = np.array([6, 8, 18], np.float32)
    img = center[None, None, :] * (1 - d[..., None]) + edge[None, None, :] * d[..., None]
    return Image.fromarray(img.astype(np.uint8))


def make_avatar(out_path, size=800, seed=3):
    C = size * 2
    img = _background(C)
    rng = random.Random(seed)
    sd = ImageDraw.Draw(img)
    for _ in range(60):
        x, y = rng.randint(0, C), rng.randint(0, C)
        r = rng.choice([1, 1, 2])
        sd.ellipse([x - r, y - r, x + r, y + r],
                   fill=(255, 255, 255, rng.randint(40, 120)))

    moon = draw_character(C)

    # warm glow behind the moon
    glow = moon.filter(ImageFilter.GaussianBlur(C * 0.03))
    glow = glow.copy()
    g = np.array(glow).astype(np.float32)
    g[..., 0] *= 0.55
    g[..., 1] *= 0.5
    g[..., 2] *= 0.35
    g[..., 3] *= 0.55
    glow = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8))

    img = Image.alpha_composite(img.convert("RGBA"), glow)
    img = Image.alpha_composite(img, moon)

    out = img.convert("RGB").resize((size, size), Image.LANCZOS)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out.save(out_path, "PNG", optimize=True)
    print(f"[avatar] {out_path}  ({out_path.stat().st_size // 1024} KB)")
    return out_path


def character_image(C=1600):
    return draw_character(C)


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Generate the crescent-moon avatar")
    ap.add_argument("--out", default=str(IMG_DIR / "avatar_lullabymoon.png"))
    ap.add_argument("--size", type=int, default=800)
    ap.add_argument("--seed", type=int, default=3)
    args = ap.parse_args()
    make_avatar(args.out, args.size, args.seed)


if __name__ == "__main__":
    main()
