#!/usr/bin/env python3
"""Style A ('keyboard blanket') thumbnail per docs/DESIGN_GUIDE.md.

3840x2160 output. Starry-night theme: navy background, big star, keyboard
blanket with a coral ribbon, sleeping lamb + baby, Bagel Fat One title, Jua
top line and the small PogunPiano wordmark on the ribbon.

All coordinates are the guide's 1280x720 units; S scales them to pixels.
Needs Jua-Regular.ttf and BagelFatOne-Regular.ttf in ~/.local/share/fonts.
"""
import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
PARTS = ROOT / "images" / "pogunpiano" / "parts"
FONTS = Path.home() / ".local/share/fonts"

S = 3                     # output pixels per guide unit
SS = 2                    # shapes are drawn larger, then shrunk, for smooth edges
W, H = 1280, 720
PART_SCALE = 3            # parts/*.png are exported at 3 px per guide unit

BG = "#26326B"
INK = "#FFF3DD"
WHITE_KEY = "#FFF3DD"
KEY_LINE = "#E3CDAF"
BLACK_KEY = "#4A2F24"
RIBBON = "#FF8373"
STITCH = "#FFD9CF"
STAR = "#FFE49A"
STAR_SMALL = "#FFC233"
SKIN = "#FFE2CF"

WORDMARK = "PogunPiano"
RIBBON_H = 54
RIBBON_TOP = [(0, 566), (200, 536), (420, 590), (640, 560),
              (820, 536), (1060, 522), (1280, 554)]
# (x, y, radius) of the small dots in the sky, kept clear of a 3-letter title
DOTS = [(620, 196, 5), (742, 44, 6), (1130, 40, 5), (604, 304, 5),
        (36, 380, 5), (500, 140, 5), (640, 34, 4), (330, 34, 4)]


def curve(points, steps=120):
    """Sample a chain of cubic Bezier segments."""
    out = []
    for i in range(0, len(points) - 1, 3):
        p0, p1, p2, p3 = points[i:i + 4]
        for k in range(steps + 1):
            t = k / steps
            a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
            out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0],
                        a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


class Pen:
    """ImageDraw in guide units."""

    def __init__(self, img, k):
        self.d, self.k = ImageDraw.Draw(img), k

    def pts(self, points):
        return [(x * self.k, y * self.k) for x, y in points]

    def poly(self, points, fill):
        self.d.polygon(self.pts(points), fill=fill)

    def dot(self, x, y, rx, fill, ry=None):
        ry = rx if ry is None else ry
        self.d.ellipse(self.pts([(x - rx, y - ry), (x + rx, y + ry)]), fill=fill)

    def line(self, points, width, fill):
        """Thick line with round ends and joints."""
        self.d.line(self.pts(points), fill=fill, width=round(width * self.k), joint="curve")
        for x, y in (points[0], points[-1]):
            self.dot(x, y, width / 2, fill)

    def star(self, x, y, scale, fill, rot=0):
        """Five-pointed star with rounded tips (same shape as characters.svg)."""
        base = [(0, -40), (12, -14), (40, -11), (19, 8), (25, 36),
                (0, 22), (-25, 36), (-19, 8), (-40, -11), (-12, -14)]
        c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        p = [(x + scale * (a * c - b * s), y + scale * (a * s + b * c)) for a, b in base]
        self.poly(p, fill)
        for a, b in zip(p, p[1:] + p[:1]):
            self.line([a, b], 16 * scale, fill)


def dashes(points, on, off, skip):
    """Split a line into dashes, leaving out the x range `skip`."""
    seg, run, drawing = [points[0]], 0.0, True
    for a, b in zip(points, points[1:]):
        run += math.dist(a, b)
        if drawing:
            seg.append(b)
        if run >= (on if drawing else off):
            if drawing and not (seg[-1][0] > skip[0] and seg[0][0] < skip[1]):
                yield seg
            drawing, run, seg = not drawing, 0.0, [b]


def paste_part(canvas, name, x, y, scale, rot):
    part = Image.open(PARTS / f"{name}.png").convert("RGBA")
    f = scale * S / PART_SCALE
    part = part.resize((round(part.width * f), round(part.height * f)), Image.LANCZOS)
    part = part.rotate(-rot, resample=Image.BICUBIC, expand=True)
    canvas.alpha_composite(part, (round(x * S - part.width / 2), round(y * S - part.height / 2)))


def draw_sky(pen):
    pen.poly(curve([(840, -40), (900, 40), (1000, 60), (1100, 80),
                    (1200, 100), (1280, 150), (1320, 220)])
             + [(1320, 600), (700, 600)]
             + curve([(700, 600), (640, 420), (560, 180), (600, -40)]), "#33428A")
    for x, y, r in DOTS:
        pen.dot(x, y, r, STAR)
    pen.star(950, 330, 6.5, STAR, -8)
    pen.star(660, 112, 0.62, STAR, 12)
    pen.star(1226, 120, 0.8, STAR_SMALL, -14)


def draw_blanket(pen, text_range):
    top = curve(RIBBON_TOP)
    mid = [(x, y + RIBBON_H / 2) for x, y in top]
    low = [(x, y + RIBBON_H) for x, y in top]
    pen.poly(mid + [(W, H), (0, H)], WHITE_KEY)
    for i in range(1, 10):
        x = 128 * i
        y = min(mid, key=lambda p: abs(p[0] - x))[1]
        pen.poly([(x - 3.5, y), (x + 3.5, y), (x + 3.5, H), (x - 3.5, H)], KEY_LINE)
        if i % 7 in (1, 2, 4, 5, 6):
            pen.poly([(x - 36, y), (x + 36, y), (x + 36, 650), (x - 36, 650)], BLACK_KEY)
            pen.dot(x, 650, 36, BLACK_KEY)
    pen.poly(top + low[::-1], RIBBON)
    for seg in dashes(mid, 20, 20, text_range):
        pen.line(seg, 7, STITCH)


def font(name, size):
    path = FONTS / name
    if not path.exists():
        raise SystemExit(f"[lamb] font not found: {path} (see docs/DESIGN_GUIDE.md, section 6)")
    return ImageFont.truetype(str(path), round(size * S))


def text(d, xy, s, fnt, fill, spacing=0):
    """Draw text from its left baseline point, in guide units."""
    x, y = xy[0] * S, xy[1] * S
    if not spacing:
        d.text((x, y), s, font=fnt, fill=fill, anchor="ls")
        return
    for ch in s:
        d.text((x, y), ch, font=fnt, fill=fill, anchor="ls")
        x += fnt.getlength(ch) + spacing * S


def make(text1, text2, top, out_path):
    k = S * SS
    shapes = Image.new("RGB", (W * k, H * k), BG)
    draw_sky(Pen(shapes, k))
    canvas = shapes.resize((W * S, H * S), Image.LANCZOS).convert("RGBA")

    paste_part(canvas, "lamb-sleep", 868, 396, 0.95, -3)
    paste_part(canvas, "baby-sleep", 1130, 462, 0.92, 7)

    blanket = Image.new("RGBA", (W * k, H * k), (0, 0, 0, 0))
    pen = Pen(blanket, k)
    draw_blanket(pen, text_range=(44, 266))
    for x, y in ((1062, 536), (1204, 542)):      # baby's hands
        pen.dot(x, y, 32, SKIN, 27)
    canvas.alpha_composite(blanket.resize((W * S, H * S), Image.LANCZOS))

    paste_part(canvas, "hoof", 734, 546, 0.78, -5)
    paste_part(canvas, "hoof", 974, 530, 0.74, 6)

    d = ImageDraw.Draw(canvas)
    title = font("BagelFatOne-Regular.ttf", 204)
    text(d, (60, 104), top, font("Jua-Regular.ttf", 60), INK)
    text(d, (60, 319), text1, title, INK)
    text(d, (60, 519), text2, title, INK)
    text(d, (62, 595), WORDMARK, font("Jua-Regular.ttf", 36), BLACK_KEY, spacing=1)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out_path, "PNG", optimize=True)
    print(f"[lamb] {out_path}  {W * S}x{H * S}  ({out_path.stat().st_size // 1024} KB)")
    return out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--title1", default="별빛")
    ap.add_argument("--title2", default="자장가")
    ap.add_argument("--top", default="3시간 아기 수면 피아노")
    # Not images/pogunpiano/: the thumbnails there are finished by hand.
    ap.add_argument("--out", default=str(ROOT / "output" / "thumb_starry-night.png"))
    args = ap.parse_args()
    make(args.title1, args.title2, args.top, args.out)


if __name__ == "__main__":
    main()
