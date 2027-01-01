#!/usr/bin/env python3
"""Generate a realistic-looking starry night sky with a detailed moon and a
single small identity line. Rendered at high resolution and downscaled for
crisp, photographic-looking output.

No external image assets: the sky, Milky Way, stars, moon surface and craters
are all procedurally generated (public-domain output).
"""
import argparse
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
IMG_DIR = ROOT / "images"

FONT_LIGHT = str(Path.home() / ".local/share/fonts/Pretendard/Pretendard-Light.otf")
IDENTITY = "lullabymoon"


def _fbm(shape, octaves, base, persistence, rng):
    h, w = shape
    total = np.zeros(shape, np.float32)
    amp, norm, res = 1.0, 0.0, base
    for _ in range(octaves):
        grid = (rng.random((res, res)) * 255).astype(np.uint8)
        up = np.asarray(Image.fromarray(grid).resize((w, h), Image.BICUBIC),
                        dtype=np.float32) / 255.0
        total += up * amp
        norm += amp
        amp *= persistence
        res *= 2
    return total / norm


def _smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _stamp(img, x, y, sigma, color, amp):
    H, W = img.shape[:2]
    r = max(1, int(math.ceil(sigma * 3)))
    x0, x1 = max(0, int(x) - r), min(W, int(x) + r + 1)
    y0, y1 = max(0, int(y) - r), min(H, int(y) + r + 1)
    if x0 >= x1 or y0 >= y1:
        return
    xs = np.arange(x0, x1) - x
    ys = np.arange(y0, y1) - y
    g = np.exp(-(xs[None, :] ** 2 + ys[:, None] ** 2) / (2 * sigma * sigma))
    img[y0:y1, x0:x1] += g[..., None] * np.asarray(color, np.float32) * amp


def _spikes(img, x, y, length, sigma, color, amp):
    H, W = img.shape[:2]
    for dx, dy in ((1, 0), (0, 1)):
        r = int(length)
        x0, x1 = max(0, int(x) - r), min(W, int(x) + r + 1)
        y0, y1 = max(0, int(y) - r), min(H, int(y) + r + 1)
        xs = np.arange(x0, x1) - x
        ys = np.arange(y0, y1) - y
        if dx:
            g = np.exp(-(ys[:, None] ** 2) / (2 * sigma * sigma)) * \
                np.exp(-(xs[None, :] ** 2) / (2 * (length * 0.5) ** 2))
        else:
            g = np.exp(-(xs[None, :] ** 2) / (2 * sigma * sigma)) * \
                np.exp(-(ys[:, None] ** 2) / (2 * (length * 0.5) ** 2))
        img[y0:y1, x0:x1] += g[..., None] * np.asarray(color, np.float32) * amp


def _moon(img, cx, cy, R, rng):
    H, W = img.shape[:2]
    pad = int(R * 1.6)
    x0, x1 = cx - pad, cx + pad
    y0, y1 = cy - pad, cy + pad
    X = np.arange(x0, x1, dtype=np.float32)
    Y = np.arange(y0, y1, dtype=np.float32)
    XX, YY = np.meshgrid(X, Y)
    dx, dy = XX - cx, YY - cy
    dist = np.sqrt(dx * dx + dy * dy)
    rn = dist / R
    z = np.sqrt(np.clip(1.0 - rn ** 2, 0.0, 1.0))

    shape = XX.shape
    tex_fine = _fbm(shape, 7, 24, 0.55, rng)
    tex_coarse = _fbm(shape, 5, 4, 0.6, rng)

    # maria (dark plains) from coarse noise
    maria = _smoothstep(0.52, 0.72, tex_coarse)
    albedo = (0.80 + 0.20 * tex_fine) * (1.0 - 0.45 * maria)

    # craters: darker bowl + bright rim toward the light (upper-left)
    for _ in range(170):
        ang = rng.random() * 2 * math.pi
        rr = math.sqrt(rng.random()) * 0.92
        u, v = rr * math.cos(ang), rr * math.sin(ang)
        px, py = cx + u * R, cy + v * R
        cr = R * (0.006 + 0.035 * rng.random() ** 2)
        d = np.sqrt((XX - px) ** 2 + (YY - py) ** 2) / cr
        bowl = -0.13 * np.clip(1 - d ** 2, 0, 1)
        rim = 0.20 * np.exp(-((d - 1.0) / 0.20) ** 2)
        # light direction toward upper-left
        lit = np.clip(0.5 + ((XX - px) * (-0.6) + (YY - py) * (-0.6)) / cr, 0.0, 1.0)
        albedo += (bowl + rim * lit) * (dist < R)

    # limb darkening
    limb = 0.50 + 0.50 * np.power(z, 0.55)
    brightness = np.clip(albedo * limb, 0.0, 1.4)

    alpha = _smoothstep(0.0, 1.0, (R - dist) / 2.0)
    moon_rgb = np.stack([brightness * 1.00,
                         brightness * 0.985,
                         brightness * 0.94], axis=-1)

    # outer glow
    glow = np.exp(-(dist / (R * 1.28)) ** 2) * 0.35 + \
        np.exp(-(dist / (R * 2.1)) ** 2) * 0.10
    gy0, gy1 = max(0, y0), min(H, y1)
    gx0, gx1 = max(0, x0), min(W, x1)
    sy0, sy1 = gy0 - (y0 - max(0, y0)), 0
    # composite within bounds
    Ys0 = max(0, -y0)
    Ys1 = Ys0 + (gy1 - gy0)
    Xs0 = max(0, -x0)
    Xs1 = Xs0 + (gx1 - gx0)
    a = alpha[Ys0:Ys1, Xs0:Xs1, None]
    m = moon_rgb[Ys0:Ys1, Xs0:Xs1]
    gl = glow[Ys0:Ys1, Xs0:Xs1, None]
    img[gy0:gy1, gx0:gx1] = img[gy0:gy1, gx0:gx1] * (1 - a) + m * a
    img[gy0:gy1, gx0:gx1] += gl * np.array([0.30, 0.28, 0.22])


def make_nightsky(out_path, size=(1280, 720), seed=1,
                  moon_cx=0.72, moon_cy=0.38, moon_r=0.20,
                  identity=IDENTITY, return_image=False):
    rng = np.random.default_rng(seed)
    SS = 2
    W, H = size[0] * SS, size[1] * SS

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    yn = yy / (H - 1)
    top = np.array([0.006, 0.008, 0.020], np.float32)
    bot = np.array([0.028, 0.033, 0.058], np.float32)
    img = top[None, None, :] * (1 - yn[..., None]) + bot[None, None, :] * yn[..., None]

    # Milky Way band: structured glow with core and dust lanes
    ang = math.radians(-20)
    dx = xx - W * 0.44
    dy = yy - H * 0.56
    v = dx * math.sin(ang) + dy * math.cos(ang)
    band = np.exp(-(v / (H * 0.22)) ** 2)
    core = np.exp(-(v / (H * 0.06)) ** 2)
    n1 = _fbm((H, W), 6, 3, 0.62, rng)
    n2 = _fbm((H, W), 8, 6, 0.5, rng)
    dust = _smoothstep(0.55, 0.82, n2)
    struct = 0.35 + 1.05 * n1
    mw = band * struct * (1.0 - 0.55 * dust)
    mw += core * band * (0.6 + 0.8 * n1) * 0.9
    img += mw[..., None] * np.array([0.070, 0.075, 0.115], np.float32)
    img += (mw ** 1.4)[..., None] * np.array([0.060, 0.045, 0.030], np.float32)

    # dense faint background stars (cheap speckle field)
    prob = 0.0011 * (0.35 + 1.3 * band)
    faint = (rng.random((H, W)) < prob).astype(np.float32)
    faint *= 0.35 + 0.65 * rng.random((H, W))
    fimg = Image.fromarray((np.clip(faint, 0, 1) * 255).astype(np.uint8))
    fimg = fimg.filter(ImageFilter.GaussianBlur(1))
    faint = np.asarray(fimg, np.float32) / 255.0
    img += faint[..., None] * np.array([0.75, 0.80, 1.0], np.float32) * 0.9

    # bright stars (denser along the band)
    count = 16000
    xs = rng.random(count) * W
    ys = rng.random(count) * H
    bandv = band[ys.astype(int), xs.astype(int)]
    keep = rng.random(count) < np.clip(0.10 + 1.3 * bandv, 0, 1)
    for x, y in zip(xs[keep], ys[keep]):
        b = rng.random() ** 2.2
        sigma = 0.5 + b * 2.1
        inten = 0.08 + 1.0 * b
        ct = rng.random()
        if ct < 0.15:
            color = (0.78, 0.84, 1.0)
        elif ct > 0.90:
            color = (1.0, 0.88, 0.72)
        else:
            color = (1.0, 1.0, 1.0)
        _stamp(img, x, y, sigma, color, inten)
        if b > 0.62:
            _spikes(img, x, y, 8 + 14 * b, 0.35, color, inten * 0.55)

    # moon
    _moon(img, int(moon_cx * W), int(moon_cy * H), int(moon_r * H), rng)

    img = np.clip(img, 0.0, 1.0)

    # bloom
    bright = np.clip(img - 0.55, 0, None)
    bimg = Image.fromarray((np.clip(bright, 0, 1) * 255).astype(np.uint8))
    bimg = bimg.filter(ImageFilter.GaussianBlur(10))
    bloom = np.asarray(bimg, np.float32) / 255.0
    img = np.clip(img + bloom * 0.35, 0, 1)

    # film grain
    grain = rng.normal(0, 0.006, img.shape[:2]).astype(np.float32)
    img = np.clip(img + grain[..., None], 0, 1)

    # vignette
    vx = (xx - W / 2) / (W / 2)
    vy = (yy - H / 2) / (H / 2)
    vig = np.clip(1.0 - 0.30 * (vx ** 2 + vy ** 2), 0, 1)
    img *= vig[..., None]

    out = Image.fromarray((img * 255).astype(np.uint8))
    out = out.resize(size, Image.LANCZOS)

    # identity text
    if identity:
        d = ImageDraw.Draw(out)
        try:
            font = ImageFont.truetype(FONT_LIGHT, 19)
        except OSError:
            font = ImageFont.load_default()
        tracking = 10
        widths = [d.textlength(ch, font=font) for ch in identity]
        total = sum(widths) + tracking * (len(identity) - 1)
        x = (size[0] - total) / 2
        y = size[1] - 44
        d.text((x + 1, y + 1), identity, font=font, fill=(0, 0, 0))
        for ch, w in zip(identity, widths):
            d.text((x, y), ch, font=font, fill=(158, 158, 168))
            x += w + tracking

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out.save(out_path, "PNG", optimize=True)
    print(f"[nightsky] {out_path}  ({out_path.stat().st_size // 1024} KB)")
    return out if return_image else out_path


def main():
    ap = argparse.ArgumentParser(description="Procedural realistic night sky")
    ap.add_argument("--out", default=str(IMG_DIR / "thumb_v3.png"))
    ap.add_argument("--size", default="1280x720")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--moon-x", type=float, default=0.72)
    ap.add_argument("--moon-y", type=float, default=0.38)
    ap.add_argument("--moon-r", type=float, default=0.20)
    args = ap.parse_args()
    w, h = (int(v) for v in args.size.lower().split("x"))
    make_nightsky(args.out, (w, h), args.seed, args.moon_x, args.moon_y,
                  args.moon_r)


if __name__ == "__main__":
    main()
