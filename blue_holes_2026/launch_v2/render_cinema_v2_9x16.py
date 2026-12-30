#!/usr/bin/env python3
"""Blue holes, vertical edition. All art is procedural except the NOAA elevation data.

Run with .venv/bin/python launch_v2/render_cinema_v2_9x16.py [--keyframes-only].
Preview PNGs go in <output stem>_keyframes next to the requested MP4.
Coordinates below are 1080 x 1920 pixels measured from the upper left.
"""

import argparse
import math
import os
import random
import subprocess
import tempfile
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "blue_holes_v2_mpl"))
import numpy as np
import rasterio
from matplotlib.backends.backend_agg import RendererAgg
from matplotlib.colors import LinearSegmentedColormap, to_rgba
from matplotlib.path import Path as Vector
from matplotlib.transforms import Affine2D
from PIL import Image, ImageDraw, ImageFont
from pyproj import Transformer

HERE = Path(__file__).resolve().parent
TILE = HERE.parent / "data/tiles/BF2HB2K7.tiff"
W, H = 1080, 1920
CUTS = (2.13, 7.67, 12.65, 19.30, 25.90)
PREVIEWS = (0.5, 6.0, 11.0, 14.5, 22.0, 26.0)
NIGHT, SONAR, PAPER, NAVY = "#060D1A", "#07101F", "#FAFAF8", "#0B1120"
WHITE, CYAN, MINT, RED = "#F4FAFF", "#62E9FF", "#63FFD0", "#FF454D"
INK, TEAL = "#102335", "#006C73"
TAU = math.tau
SIN, COS = math.sin, math.cos
URL = "github.com/rpinho/ocean/tree/main/blue_holes_2026"


def smooth(u):
    u = min(1, max(0, u))
    return u * u * (3 - 2 * u)


@lru_cache(None)
def font(style, size):
    filename, index, fallback = {
        "display": ("Avenir Next Condensed.ttc", 8, "DejaVuSans-Bold.ttf"),
        "bold": ("Avenir Next.ttc", 0, "DejaVuSans-Bold.ttf"),
        "body": ("Avenir Next.ttc", 5, "DejaVuSans.ttf"),
        "mono": ("Menlo.ttc", 1, "DejaVuSansMono-Bold.ttf"),
        "serif": ("Supplemental/Georgia.ttf", 0, "DejaVuSerif.ttf"),
    }[style]
    path = Path("/System/Library/Fonts") / filename
    if path.exists():
        return ImageFont.truetype(str(path), size, index=index)
    from matplotlib import get_data_path

    return ImageFont.truetype(str(Path(get_data_path()) / "fonts/ttf" / fallback), size)


@lru_cache(512)
def typeset(s, size, style, width):
    """Fit by actual ink bounds, including bearings and descenders."""
    while True:
        f = font(style, size)
        l, t, r, b = f.getbbox(s)
        if r - l <= width:
            return f, l, t, r, b
        size = min(size - 1, int(size * width / (r - l)))


@lru_cache(256)
def rgba(color):
    return to_rgba(color)


class Frame:
    """Antialiased Agg geometry followed by an independent, checked PIL type layer."""

    def __init__(self, bg):
        self.image = Image.new("RGB", (W, H), bg)
        self.agg = RendererAgg(W, H, 72)
        self.gc = self.agg.new_gc()
        self.gc.set_capstyle("round")
        self.gc.set_joinstyle("round")
        self.gc.set_snap(False)
        self.flip = Affine2D().scale(1, -1).translate(0, H)
        self.labels = []

    def gradient(self, stops):
        y, colors = zip(*stops)
        rgb = np.array([rgba(c)[:3] for c in colors]) * 255
        values = np.arange(y[0], y[-1])
        strip = np.stack([np.interp(values, y, ch) for ch in rgb.T], axis=-1)
        self.image.paste(Image.fromarray(strip.astype("uint8")[:, None]).resize((W, len(strip))), (0, y[0]))

    def path(self, path, color, width=0, alpha=1, transform=None):
        color = (*rgba(color)[:3], alpha)
        self.gc.set_linewidth(width)
        self.gc.set_foreground(color, isRGBA=True)
        self.agg.draw_path(
            self.gc, path, self.flip if transform is None else transform + self.flip, None if width else color
        )

    def line(self, xy, color, width=2, alpha=1):
        self.path(Vector(xy), color, width, alpha)

    def poly(self, xy, color, alpha=1):
        self.path(Vector(xy), color, 0, alpha)

    def oval(self, x, y, rx, ry, color, alpha=1, width=0):
        tr = Affine2D().scale(rx, ry).translate(x, y)
        self.path(Vector.unit_circle(), color, width, alpha, tr)

    def glow(self, x, y, rx, ry, color, strength=1):
        for k in range(20, 0, -1):
            self.oval(x, y, rx * k / 20, ry * k / 20, color, strength * (21 - k) / 280)

    def box(self, x, y, w, h, fill, radius=20, border=None, lw=2):
        r = radius
        outline = Vector(
            [
                (x + r, y),
                (x + w - r, y),
                (x + w, y),
                (x + w, y + r),
                (x + w, y + h - r),
                (x + w, y + h),
                (x + w - r, y + h),
                (x + r, y + h),
                (x, y + h),
                (x, y + h - r),
                (x, y + r),
                (x, y),
                (x + r, y),
            ],
            [1] + [2, 3, 3] * 4,
        )
        self.path(outline, fill)
        if border:
            self.path(outline, border, lw)

    def text(self, x, y, s, size, color=WHITE, style="bold", align="left", width=900):
        f, l, t, r, b = typeset(s, size, style, width)
        x = round(x - (r - l) * {"left": 0, "center": 0.5, "right": 1}[align])
        y = round(y - (b - t) / 2)
        bounds = x, y, x + r - l, y + b - t
        if not (65 <= x and bounds[2] <= 1015 and 192 <= y and bounds[3] <= 1670):
            raise ValueError(f"Outside title safe area: {s} {bounds}")
        for other, _, previous, *_ in self.labels:
            if x < other[2] and y < other[3] and bounds[2] > other[0] and bounds[3] > other[1]:
                raise ValueError(f"Overlapping labels: {previous}, {s}")
        self.labels.append((bounds, (x - l, y - t), s, color, f))

    def finish(self, visible_top=0, visible_bottom=H):
        self.image = Image.alpha_composite(
            self.image.convert("RGBA"), Image.fromarray(np.asarray(self.agg.buffer_rgba()))
        ).convert("RGB")
        draw = ImageDraw.Draw(self.image)
        for bounds, pos, s, color, f in self.labels:
            # Keep each line intact as the laser crosses the artwork.
            if visible_top <= bounds[1] and bounds[3] <= visible_bottom:
                draw.text(pos, s, color, font=f)
        return self.image


def eyebrow(f, title, color=CYAN):
    for i in range(3):
        f.line([(78 + j, 209 + 11 * i + 3 * SIN(j * 0.14)) for j in range(51)], color, 4)
    f.text(152, 220, title, 32, color, "mono", width=850)


def arrow(f, x, y, dx, dy, color, w=8, head=25):
    length = math.hypot(dx, dy)
    u, v = dx / length, dy / length
    tx, ty = x + dx, y + dy
    a, b = tx - u * head, ty - v * head
    f.line([(x, y), (a, b)], color, w)
    f.poly(
        [(tx, ty), (a - v * head * 0.6, b + u * head * 0.6), (a + v * head * 0.6, b - u * head * 0.6)], color
    )


def myth(t):
    f = Frame(NIGHT)
    f.gradient([(465, NIGHT), (770, "#093E5A"), (1030, "#07243B"), (1450, NIGHT)])
    eyebrow(f, "MYTH:", "#FF767A")
    f.text(73, 331, "OCEAN", 180, WHITE, "display")
    f.text(73, 477, "BATHTUB DRAIN", 152, WHITE, "display", width=932)
    # Project a descending spiral onto a tapered funnel. Rotate partial arcs
    # and foam individually so that motion remains visible on the circular rim.
    f.glow(540, 800, 710, 265, "#1199C2")
    for j in range(100, -1, -1):
        p = j / 100
        r = 40 + 405 * (1 - p) ** 3
        y = 786 + 585 * p
        f.oval(540, y, r, r * 0.285, "#0C7099" if j % 3 else "#139CC1")
    f.oval(540, 786, 411, 117, "#063854")
    f.oval(540, 786, 310, 85, NIGHT)
    for k in range(6):
        p = np.linspace(0, 1, 470)
        a = k * TAU / 6 + 23 * p + 4 * t
        r = 42 + 418 * (1 - p) ** 3
        x = 540 + r * np.cos(a)
        y = 778 + 590 * p + r * 0.28 * np.sin(a)
        f.line(np.c_[x, y], "#68E7FF", 3, 0.52)
    rng = random.Random(10)
    for i in range(185):
        p = (rng.random() + t * 0.32) % 1
        ang = rng.random() * TAU + t * (3 + 4 * p)
        r = (44 + 438 * (1 - p) ** 3) * rng.uniform(0.93, 1.12)
        y = 772 + 599 * p
        a = np.linspace(ang, ang + rng.uniform(0.05, 1.2), 32)
        f.line(
            np.c_[540 + r * np.cos(a), y + r * 0.27 * np.sin(a)],
            rng.choice([WHITE, "#43CAEF", "#7FF9FF"]),
            rng.uniform(1, 6),
            0.83,
        )
    for j in range(75):
        a = rng.random() * TAU + t * 1.6
        r = rng.uniform(430, 680)
        f.oval(540 + r * COS(a), 764 + 0.25 * r * SIN(a), 4, 2.5, WHITE, 0.7)
    for x, y in [(540, 703), (244, 914), (836, 914), (540, 1180)]:
        arrow(f, x, y + 10 * SIN(7 * t), 0, 154, "#FF6667", 18, 48)
    for i, (a, b) in enumerate([(201, 879), (879, 201)]):
        u = smooth((t - 0.035 - i * 0.14) / 0.23)
        if u:
            pts = [(a, 663), (a + (b - a) * u, 1355 - 692 * (1 - u))]
            f.line(pts, "#270D1A", 61, 0.84)
            f.line(pts, RED, 46)
    f.box(79, 1460, 922, 152, "#3A101D", 32, RED, 4)
    f.text(540, 1536, "FAKE CGI - NOT A DRAIN", 86, "#FFEBE8", "display", "center", 850)
    return f.finish()


def wildlife(f, t):
    """Local vector outlines with articulated tail and flippers."""
    x, y = 701 + 58 * SIN(t * 0.75), 866 + 4 * SIN(t * 1.6)

    def shape(points, color, scale=1):
        f.poly([(x + a * scale, y + b * scale) for a, b in points], color)

    dark = "#03182C"
    tail = 12 * SIN(t * 4)
    shape(
        [
            (-178, -4),
            (-161, -13),
            (-113, -24),
            (-40, -29),
            (-26, -44),
            (-2, -69),
            (4, -66),
            (8, -45),
            (21, -23),
            (91, -8),
            (108, -21),
            (110, -8),
            (145, -3),
            (165, -33),
            (197, -55 + tail),
            (180, -20),
            (174, 1),
            (197, 38 + tail),
            (165, 23),
            (145, 6),
            (104, 11),
            (112, 22),
            (87, 13),
            (20, 23),
            (-10, 25),
            (21, 52),
            (9, 53),
            (-52, 38),
            (-71, 25),
            (-118, 22),
            (-148, 14),
            (-138, 9),
            (-163, 8),
            (-178, 2),
        ],
        dark,
    )
    shape([(-157, 10), (-115, 14), (-74, 18), (-104, 20), (-134, 17)], "#608E99")
    for k in range(4):
        f.line([(x - 91 + k * 7, y - 8), (x - 88 + k * 7, y), (x - 89 + k * 7, y + 7)], "#40738A", 2)
    f.oval(x - 139, y - 3, 3, 3, "#BEF9FD")
    # Near-side view of the carapace, neck, beak, rear feet and two foreflippers.
    x, y = 538 + 17 * SIN(t * 0.87), 975 + 4 * COS(t * 1.8)
    flap = SIN(3 * t)
    shape([(25, -9), (61, -32), (94, -38 - 7 * flap), (91, -28 - 7 * flap), (52, -4)], dark)
    shape(
        [
            (-52, 2),
            (-84, 11),
            (-97, 23),
            (-75, 23),
            (-48, 17),
            (-68, 35),
            (-47, 33),
            (-22, 15),
            (29, 16),
            (46, 10),
            (62, 0),
            (79, -3),
            (89, -12),
            (85, -23),
            (73, -29),
            (61, -26),
            (50, -15),
            (33, -13),
        ],
        dark,
    )
    shape(
        [
            (-76, 8),
            (-61, -16),
            (-42, -31),
            (-19, -37),
            (5, -35),
            (28, -27),
            (48, -10),
            (41, 1),
            (10, 10),
            (-32, 14),
        ],
        "#072B37",
    )
    for pts in [
        [(-72, 7), (-29, 7), (14, 1), (40, -9)],
        [(-47, -26), (-34, -9), (-36, 6)],
        [(-34, -9), (-8, -16), (10, 1)],
        [(-8, -16), (-3, -32)],
        [(9, 0), (24, -17), (17, -29)],
    ]:
        f.line([(x + a, y + b) for a, b in pts], "#3D8681", 2.5)
    shape([(9, 9), (26, 32), (63, 48 + 9 * flap), (70, 45 + 9 * flap), (53, 18), (36, 4)], dark)
    f.oval(x + 76, y - 19, 2.7, 2.7, MINT)
    for i, (a, b, s) in enumerate(
        [
            (895, 941, 1),
            (956, 918, 0.72),
            (1004, 953, 0.8),
            (864, 978, 0.7),
            (937, 983, 0.92),
            (987, 1003, 0.6),
            (1034, 908, 0.52),
            (390, 845, 0.60),
            (414, 817, 0.45),
        ]
    ):
        x, y = a + 14 * COS(1.3 * t + i * 0.4), b + 7 * SIN(t * 3 + i)
        shape(
            [
                (-30, 0),
                (-19, -9),
                (-6, -13),
                (6, -19),
                (8, -11),
                (17, -4),
                (33, -14),
                (29, 0),
                (33, 14),
                (17, 4),
                (7, 12),
                (-12, 11),
                (-23, 6),
            ],
            "#FFCF68",
            s,
        )
        f.oval(x - 17 * s, y - 2 * s, 2 * s, 2 * s, dark)
        f.line([(x + 2 * s, y - 10 * s), (x - 2 * s, y + 10 * s)], "#B36435", s * 5)


def coast(x, close):
    """Piecewise coastal profile from the upland to the sandy terrace."""
    xx = [0, 112, 215, 275, 318, 355, 410, 472, 1080]
    yy = (
        [641, 654, 683, 708, 750, 836, 873, 893, 893]
        if close
        else [695, 703, 720, 743, 786, 887, 1023, 1090, 1090]
    )
    return np.interp(x, xx, yy) + 2 * np.sin(x * 0.04) + 1.5 * np.cos(x * 0.084)


def limestone(f, close):
    rng = random.Random(46)
    x = np.arange(-5, 1091, 6)
    top = coast(x, close)
    palette = ["#AA885E", "#85684D", "#684F41", "#5D493D", "#765B48", "#463B36"]
    for j in range(18):
        y = 605 + 47 * j + 7 * np.sin(x * 0.012 + j * 0.41) + 5 * np.sin(x * 0.026 + j * 0.9)
        upper = np.maximum(top, y)
        lower = np.maximum(top, y + 65)
        f.poly(np.r_[np.c_[x, upper], np.c_[x[::-1], lower[::-1]]], palette[j % 6])
        for dy in [1, 6, 19, 40]:
            f.line(np.c_[x, np.maximum(top, y + dy)], "#FFE2A0", 1.5, 0.26)
        for a in range(rng.randrange(0, 120), 1080, 144):
            k = a // 6
            if y[k] > top[k]:
                f.line(
                    [(a, y[k]), (a - 9, y[k] + 17), (a - 4, y[k] + 26), (a - 11, y[k] + 48)],
                    "#302A2A",
                    3,
                    0.55,
                )
    # Solution pores and mineral flecks below the local surface only.
    for i in range(830):
        k = rng.randrange(len(x))
        a, b = x[k], rng.uniform(top[k] + 14, 1350)
        r = rng.uniform(1, 6) if i % 8 else rng.uniform(6, 15)
        f.oval(a, b, r, r * rng.uniform(0.35, 0.88), "#231F21" if i % 3 else "#FEE2AD", 0.55)
    f.line(np.c_[x, top], "#EECB8E", 18)
    f.line(np.c_[x, top - 6], "#FFECB7", 5)
    f.line(np.c_[x[:52], top[:52] - 6], "#287655", 28)
    f.line(np.c_[x[:52], top[:52] - 17], "#94DB62", 9)


def palm(f, x, y, s):
    f.line([(x + 16 * s, y + 90 * s), (x + 5 * s, y + 45 * s), (x, y)], "#493D30", 11 * s)
    for sign in (-1, 1):
        for j in range(3):
            a = np.linspace(0, 1, 18)
            xx = x + sign * (69 - 11 * j) * a * s
            yy = y + ((39 * j - 20) * a - 120 * a * (1 - a)) * s
            f.poly(
                np.r_[np.c_[xx, yy], np.c_[xx, yy + 15 * s * np.sin(a * math.pi)][::-1]],
                ["#5FCE82", "#28A678", "#13775B"][j],
            )
            for k in range(4, 16, 3):
                f.line([(xx[k], yy[k] + 4 * s), (xx[k] + sign * 9 * s, yy[k] + 20 * s)], "#46AF67", 3 * s)


def rain(f, t, close):
    floor = 642 if close else 697
    cloud = floor - 137
    for a, b, r in [(30, 0, 37), (72, -18, 50), (118, -31, 51), (164, -9, 43), (211, 0, 28)]:
        f.oval(a + 4 * SIN(t), cloud + b + 13, r, r * 0.8, "#547D9D")
    for a, b, r in [(40, 1, 36), (87, -14, 44), (129, -6, 40), (172, 5, 29)]:
        f.oval(a, cloud + b + 21, r, r * 0.69, "#91B3CD")
    for i in range(22):
        x = 11 + (i * 49) % 220
        end = float(coast(x, close)) - 21
        p = (t * 1.47 + i * 0.618) % 1
        y = cloud + 48 + (end - cloud - 48) * p
        f.line([(x + 6, y - 14), (x, y)], CYAN, 4)
        if p > 0.83:
            f.oval(x, end, (p - 0.83) * 90, 3, WHITE, 0.8, 2)
    palm(f, 259, float(coast(275, close)) - 104, 0.99)
    palm(f, 195, float(coast(206, close)) - 77, 0.71)
    return floor


def florida_label(f, floor):
    f.box(71, floor + 29, 193, 54, "#102F30", 12)
    f.text(167, floor + 56, "FLORIDA", 31, "#D6FFA5", "mono", "center")


def reef(f, t):
    rng = random.Random(33)

    def branch(x, y, length, angle, n, color):
        u, v = x + length * SIN(angle), y - length * COS(angle)
        f.line([(x, y), (u, v)], color, 2 + 2 * n)
        if n:
            for sign in [-1, 1]:
                branch(u, v, length * 0.72, angle + sign * rng.uniform(0.2, 0.88), n - 1, color)

    for a, h, col in [
        (492, 46, "#FFAD75"),
        (569, 38, "#D85B49"),
        (623, 46, "#FF8564"),
        (878, 50, "#FBAB68"),
        (914, 68, "#E95958"),
        (1021, 45, "#FF996E"),
    ]:
        branch(a, 1086, h * 0.42, 0.1 * SIN(t + a), 3, col)
    for x in [453, 524, 589, 654, 858, 959, 983, 1052]:
        for i in range(6):
            a = rng.uniform(-24, 24)
            f.poly(
                [
                    (x - 5, 1089),
                    (x + a * 0.28, 1060),
                    (x + a + 6 * SIN(t + i), rng.uniform(1043, 1068)),
                    (x + a * 0.6 + 5, 1063),
                    (x + 6, 1089),
                ],
                rng.choice(["#29AA84", "#9ED862", "#13695B"]),
            )
    for i in range(74):
        a = rng.choice([rng.randrange(457, 669), rng.randrange(844, 1080)])
        f.oval(
            a, 1088, rng.randrange(4, 15), rng.randrange(3, 10), rng.choice(["#B77149", "#573E37", "#E8A977"])
        )


def flow_path(nodes):
    """Resample a Catmull-Rom curve by arc length for even particle speeds."""
    p = np.array([nodes[0], *nodes, nodes[-1]], float)
    u = np.linspace(0, 1, 42, endpoint=False)[:, None]
    curve = np.vstack(
        [
            b + 0.5 * u * (c - a + u * (2 * a - 5 * b + 4 * c - d + u * (3 * (b - c) + d - a)))
            for a, b, c, d in zip(p, p[1:], p[2:], p[3:])
        ]
        + [p[-1:]]
    )
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(curve, axis=0), axis=1))]
    return np.stack([np.interp(np.arange(0, d[-1], 3), d, c) for c in curve.T], axis=1)


def plumbing(f, t, close, tide):
    rim = 893 if close else 1090
    center = 746 if close else 762
    floor = 642 if close else 697
    # The recharge paths join the same main passage that opens at the rim.
    paths = [
        ([(102, floor), (83, 805), (134, 951), (104, 1118), (164, 1195)], 16),
        ([(231, floor + 28), (251, 872), (227, 988), (278, 1108), (265, 1187)], 11),
        ([(85, 1048), (166, 1020), (305, 1060), (414, 1110), (490, 1171)], 22 if close else 12),
        ([(164, 1195), (278, 1183), (380, 1254), (550, 1290), (668, 1249), (center, 1174)], 32),
        (
            [
                (104, 1118),
                (164, 1195),
                (267, 1186),
                (383, 1200),
                (506, 1169),
                (644, 1212),
                (center, 1174),
                (center - 7, rim + 52),
                (center, rim),
            ],
            62 if close else 46,
        ),
    ]
    if close:
        paths.insert(2, ([(227, 988), (334, 960), (440, 1010), (563, 996), (622, 1050), (center, 1051)], 36))
    curves = [(flow_path(n), w) for n, w in paths]
    for color, delta in [("#BC976D", 12), ("#332C2D", 7), ("#05273D", 0)]:
        for curve, w in curves:
            f.line(curve, color, w + delta)
            if w > 25:
                for k in range(0, len(curve), 6):
                    r = w * (0.48 + 0.24 * SIN(k * 0.11) ** 2 + 0.09 * COS(k)) + delta * 0.5
                    f.oval(*curve[k], r * 1.18, r, color)
    # Widen the shaft with undercut ledges and a clean aperture through the sand.
    width = 109 if close else 83
    profile = [
        (1, -10),
        (0.85, 24),
        (0.91, 43),
        (0.68, 68),
        (0.66, 94),
        (0.85, 116),
        (0.72, 154),
        (0.73, 207),
        (0.88, 235),
        (0.65, 283),
        (0.28, 315),
    ]
    sides = []
    for sign in (-1, 1):
        side = [
            (center + sign * width * (w + 0.046 * SIN(i * sign)), rim + d)
            for i, (w, d) in enumerate(profile)
            if rim + d <= 1215
        ]
        sides.append(side)
    for edge in sides:
        f.line(edge, "#BB9360", 10)
        f.line(edge, "#231E22", 5)
    f.poly(sides[0] + [(center, 1221)] + sides[1][::-1], "#05273D")
    for j in range(1, 4):
        for edge in sides:
            f.line([(center + (x - center) * (1 - j * 0.13), y) for x, y in edge], "#1683A8", 2, 0.32)
    f.oval(center, rim - 6, width, 17, "#064461")
    f.glow(center, rim - 25, 224, 190, "#12FDC5", 0.94)
    for idx, (curve, w) in enumerate(curves):
        for size, opacity in [(w * 0.8, 0.13), (w * 0.49, 0.23), (3, 0.8)]:
            f.line(curve, "#1FCFF6", size, opacity)
        for i in range(0, len(curve), 16):
            k = int((i + 34 * t + idx * 8) % len(curve))
            x, y = curve[k]
            f.oval(x, y, 8, 8, CYAN, 0.19)
            f.oval(x, y, 3.5, 3.5, "#CEFFFF")
    for x, y in [(285, 1187), (480, 1176), (587, 1200)]:
        arrow(f, x, y, 40, -4 if x < 500 else 13, MINT, 5, 17)
    # Oscillating outflow stays upward through the full schematic tidal cycle.
    for j, dx in enumerate([-49, 0, 49]):
        height = (125 if close else 133) + 15 * (1 - tide) + 6 * SIN(t * 3 + j) - abs(dx) * 0.85
        arrow(f, center + dx * 0.72, rim + 35, dx * 0.44, -height, MINT if j != 1 else "#AAFFFF", 9, 26)
    for i in range(32):
        p = (0.5 * t + i * 0.378) % 1
        f.oval(
            center + (70 + 38 * p) * SIN(i * 9 + 0.9 * t),
            rim + 64 - p * 192,
            2 + i % 3,
            2 + i % 3,
            MINT,
            1 - p,
            1.6,
        )


def tidal_panel(f, phase):
    f.box(71, 1388, 938, 271, "#0C1D30", 27, "#25516A")
    f.text(109, 1442, "TIDAL BREATHING CYCLE", 36, WHITE, "display", width=435)
    f.box(577, 1415, 402, 53, "#321B2A", 26, "#A74954")
    for d in (-1, 1):
        f.line([(599, 1441 + d * 10), (619, 1441 - d * 10)], "#FF7478", 5)
    f.text(638, 1441, "NO BATHTUB VORTEX", 26, "#FFADB0", "mono", width=320)
    for y, label in [(1517, "HIGH TIDE"), (1611, "LOW TIDE")]:
        f.text(108, y, label, 28, "#ABCCDA", "mono")
        f.line([(292, y), (966, y)], "#294458", 2)
    x = np.linspace(292, 966, 241)
    y = 1564 - 47 * np.sin((x - 292) * TAU / 674)
    f.poly([*zip(x, y), (966, 1626), (292, 1626)], "#10445B", 0.62)
    f.line(np.c_[x, y], CYAN, 5)
    x0, y0 = 292 + 674 * (phase % 1), 1564 - 47 * SIN(phase * TAU)
    f.line([(x0, 1500), (x0, 1625)], MINT, 2, 0.75)
    f.oval(x0, y0, 22, 22, MINT, 0.2)
    f.oval(x0, y0, 11, 11, MINT)


def cutaway(t, close, visible_top=0):
    f = Frame(NIGHT)
    phase = (t - 7.67) / 4.98
    tide = SIN(TAU * phase)
    sea = (733 - 16 * tide) if close else 774
    rim = 893 if close else 1090
    f.gradient(
        [
            (424 if close else 470, NIGHT),
            (int(sea) - 12, "#1A5473"),
            (int(sea) + 12, "#0996B7"),
            (rim, "#054167"),
            (1360, NIGHT),
        ]
    )
    if close:
        eyebrow(f, "UNDERGROUND")
        f.text(72, 344, "LIMESTONE PLUMBING", 112, WHITE, "display", width=936)
    else:
        eyebrow(f, "REAL BLUE HOLES:", MINT)
        f.text(72, 317, "AQUIFER SPRINGS", 123, WHITE, "display", width=934)
        f.text(72, 432, "& REEF OASES", 123, MINT, "display", width=934)
    # Fine sunbeams and suspended specks behind the animals.
    rng = random.Random(97)
    for i in range(20):
        a = rng.uniform(350, 1380) + 14 * SIN(t * 0.7 + i)
        f.poly([(a, sea), (a + 27, sea), (a - 88, rim), (a - 171, rim)], "#96F4EF", 0.045)
    for i in range(105):
        x = rng.uniform(352, 1080)
        y = sea + ((rng.random() - 0.044 * t) % 1) * (rim - sea)
        f.oval(x, y, 1 + i % 3, 1 + i % 3, "#D2F8FF", 0.36)
    x = np.arange(275, 1090, 3)
    y = sea + 3 * np.sin(x * 0.05 + t * 2) + 2 * np.sin(x * 0.09 - t)
    f.line(np.c_[x, y], "#5BD5DF", 13)
    f.line(np.c_[x, y - 4], "#CDFBFF", 4)
    limestone(f, close)
    land = rain(f, t, close)
    plumbing(f, t, close, tide)
    florida_label(f, land)
    for y in range(1320, 1380):
        f.line([(0, y), (W, y)], NIGHT, 2, smooth((y - 1320) / 60))
    f.poly([(0, 1379), (W, 1379), (W, 1530), (0, 1530)], NIGHT)
    if close:
        f.text(380, 512, "Higher hydraulic head", 41, WHITE)
        f.line([(377, 550), (350, 550), (350, 687), (319, 687)], CYAN, 3)
        f.oval(319, 687, 6, 6, CYAN)
        f.text(998, 660, "Spring outflow", 35, MINT, "bold", "right")
        f.line([(998, 698), (749, 698), (749, 714)], MINT, 3)
        f.box(73, 815, 331, 112, "#2B292B", 15)
        f.text(238, 846, "POROUS", 29, "#FFD898", "mono", "center")
        f.text(238, 895, "LIMESTONE", 40, WHITE, "bold", "center")
        tidal_panel(f, phase)
    else:
        reef(f, t)
        wildlife(f, t)
        f.text(995, 632, "Aquifer spring", 40, MINT, "bold", "right")
        f.line([(995, 679), (761, 679), (761, 736)], MINT, 3)
        f.oval(761, 736, 7, 7, MINT)
        f.box(74, 850, 269, 116, "#302C2C", 16)
        f.text(209, 884, "FLORIDAN", 33, "#FFDAA6", "mono", "center")
        f.text(209, 933, "AQUIFER", 42, WHITE, "bold", "center")
        f.box(71, 1388, 938, 271, "#0B2030", 27, "#216175", 2)
        f.text(114, 1442, "WHY IT MATTERS:", 32, MINT, "mono")
        for i, s in enumerate(
            ["Connects Florida's drinking-water", "aquifer to the sea & fuels", "biodiversity oases."]
        ):
            f.text(112, 1504 + 55 * i, s, 48, WHITE, "bold", width=856)
    return f.finish(visible_top=visible_top)


@lru_cache(1)
def load_c1_mesh():
    """Keep only W00424_MB_16m_MLLW_3of3 cells, per the tile's contributor table.

    C1 is the floor point. Shift the window toward the half-depth centroid
    (80 m east, 112 m north) to frame the whole depression. Do not fill gaps.
    """
    with rasterio.open(TILE) as src:
        project = Transformer.from_crs("EPSG:4326", src.crs, always_xy=True)
        row, col = src.index(*project.transform(-80.419792, 24.773856))
        if src.res != (8, 8):
            raise ValueError(f"Expected the 8 m BlueTopo grid, got {src.res}")
        z, contributor = src.read((1, 3), window=((row - 66, row + 39), (col - 42, col + 63)))[:, ::2, ::2]
    valid = np.isfinite(z) & (contributor == 201386)
    if not valid[33, 21] or abs(z[33, 21] + 262.82) > 0.1:
        raise ValueError("C1 floor or W00424 contributor does not match the audited tile")
    x, y = np.meshgrid(np.arange(-26, 27) * 16.0, np.arange(26, -27, -1) * 16.0)
    vertices = np.stack((x, y, z + 194.7), axis=-1).reshape(-1, 3)
    corners = np.arange(z.size).reshape(z.shape)[:-1, :-1, None] + [0, 1, 54, 53]
    faces = vertices[corners[valid.ravel()[corners].all(axis=2)]]
    centers = faces.mean(axis=1)
    # Relative elevation drives both the surface and the grid colour.
    ramp = LinearSegmentedColormap.from_list(
        "relief", ["#25174D", "#27339B", "#0756B9", "#038DC2", "#18CEBF", "#B3F6B5"]
    )
    depth = np.clip(1 + centers[:, 2] / 68.1, 0, 1)
    fill = ramp(depth)
    edge = ramp(depth)
    edge[:, :3] = 0.32 * edge[:, :3] + 0.68 * np.array([0.23, 0.94, 1.0])
    edge[depth > 0.76, :3] = fill[depth > 0.76, :3] * [0.28, 0.62, 0.72]
    fill[:, :3] *= 0.84
    return faces, centers, fill, edge, ramp


def survey(t, visible_bottom=H):
    f = Frame(SONAR)
    u = (t - CUTS[2]) / (CUTS[3] - CUTS[2])
    eyebrow(f, "NOAA BLUETOPO  /  W00424")
    f.text(73, 315, "57 NOAA Seafloor Maps Scanned", 78, WHITE, "display", width=935)
    f.text(73, 412, "· 7 Unresolved Keys Pits", 90, MINT, "display", width=935)
    f.line([(78, 493), (1002, 493)], "#204257", 2)
    f.text(78, 548, "Candidate C1", 48)
    f.text(1002, 548, "FLORIDA KEYS", 30, CYAN, "mono", "right")
    f.glow(540, 952, 650, 512, "#064A6D", 0.8)
    for a in range(100, 1000, 55):
        f.line([(a, 610), (a, 1320)], "#30637B", 1, 0.3)
    for b in range(635, 1320, 55):
        f.line([(74, b), (1006, b)], "#30637B", 1, 0.3)
    for x, s in [(74, 1), (1006, -1)]:
        for y, d in [(608, 1), (1321, -1)]:
            f.line([(x + s * 36, y), (x, y), (x, y + d * 36)], "#45819C", 3)

    faces, centers, fill, edge, ramp = load_c1_mesh()
    # Orthographic camera. Paint the height field back to front in ground
    # plane order so the nearer walls occlude the deeper parts of the bowl.
    a = math.radians(-47 + 97 * u)
    el = math.radians(48 + 6 * SIN(u * math.pi))
    across = np.array([COS(a), SIN(a), 0])
    toward = np.array([SIN(a), -COS(a), 0])
    down = SIN(el) * toward - np.array([0, 0, 2.5 * COS(el)])
    projected = faces @ np.stack((across, down), axis=1)
    lo = projected.min(axis=(0, 1))
    hi = projected.max(axis=(0, 1))
    scale = min(np.array([908, 688]) / (hi - lo))
    xy = (projected - (lo + hi) / 2) * scale + [540, 964]
    order = np.argsort(centers @ toward)
    paths = [Vector(np.vstack((quad, quad[0]))) for quad in xy[order]]
    f.gc.set_linewidth(1.2)
    f.agg.draw_path_collection(
        f.gc,
        f.flip,
        paths,
        np.empty((0, 3, 3)),
        np.empty((0, 2)),
        Affine2D(),
        fill[order],
        edge[order],
        [1.25],
        [(0, None)],
        [True],
        [],
        "screen",
    )

    f.text(77, 1373, "0 m", 25, WHITE, "mono")
    for i in range(220):
        f.line([(147 + i, 1366), (147 + i, 1380)], tuple(ramp(1 - i / 219)), 2)
    f.text(385, 1373, "68.1 m drop", 25, WHITE, "mono")
    f.text(1002, 1373, "2.5x vertical scale", 26, "#ABC9D6", "mono", "right")
    for j, (big, small, col) in enumerate(
        [
            ("223 ft", "68.1 m drop", CYAN),
            ("1,214 ft", "370 m wide at half depth", MINT),
            ("38.4°", "Wall slope", "#FFCB7C"),
        ]
    ):
        x = 72 + 318 * j
        f.box(x, 1422, 299, 161, "#0C2034", 32, "#25516A", 2)
        f.text(x + 150, 1481, big, 69, col, "display", "center", 266)
        f.text(x + 150, 1546, small, 30, WHITE, "bold", "center", 267)
    f.text(540, 1637, "BF2HB2K7.tiff  ·  24.7739°N  80.4198°W", 29, "#ABC9D6", "mono", "center")
    return f.finish(visible_bottom=visible_bottom)


def audit(t):
    f = Frame(PAPER)
    eyebrow(f, "NOAA BLUETOPO  /  COVERAGE AUDIT", TEAL)
    f.text(72, 329, "What the maps missed", 90, INK, "serif", width=934)
    f.line([(74, 417), (1006, 417)], INK, 3)
    rust = "#A6342D"
    # Each group has its own datum. The hollow historical bars are published
    # bottom depths. Solid bars show measured local relief in the Keys.
    groups = [
        (
            485,
            "West Florida Shelf",
            "1950s soundings",
            "Reported depth below sea level",
            rust,
            [("Amberjack Hole", ">350 ft", 350, "MISSED"), ("Green Banana", "~425 ft", 425, "MISSED")],
        ),
        (
            897,
            "Florida Keys",
            "Modern multibeam",
            "Measured drop below the shelf",
            TEAL,
            [
                ("Candidate C1", "223 ft", 223, "ROV NEEDED"),
                ("Marathon", "200 ft", 200, "CONTROL"),
                ("Candidate C4", "103 ft", 103, "ROV NEEDED"),
            ],
        ),
    ]
    for group, (y, region, method, unit, col, rows) in enumerate(groups):
        f.text(75, y, region, 47, INK, "bold", width=480)
        f.text(1004, y, method, 36, col, "bold", "right", 415)
        f.text(76, y + 60, unit, 32, "#465866", "body")
        for i, (name, value, feet, status) in enumerate(rows):
            cy = y + 138 + i * 122
            f.text(75, cy, name, 39, INK)
            f.text(750, cy, value, 38, INK, "bold", "right")
            f.text(1005, cy + 24, status, 29, col, "mono", "right")
            u = smooth((t - CUTS[3] - 0.09 * i - 0.18 * group) / 0.61)
            right = 77 + feet * 1.57 * u
            f.line([(77, cy + 47), (750, cy + 47)], "#DEE4E4", 2)
            if right > 78:
                f.box(
                    77,
                    cy + 35,
                    right - 77,
                    24,
                    "#FBDCD4" if not group else col,
                    0,
                    col if not group else None,
                    2,
                )
    f.line([(74, 828), (1006, 828)], "#C6D1D4", 2)
    f.box(71, 1390, 938, 266, INK, 19)
    f.text(111, 1448, "HONEST CROSS-LAB AUDIT", 32, MINT, "mono")
    f.text(111, 1524, "7 real Keys pits found, 0 verified new karst yet.", 40, WHITE, width=858)
    f.text(111, 1596, "All 7 need ROV confirmation.", 47, WHITE, width=858)
    return f.finish()


def closer(t):
    f = Frame(NAVY)
    p = t - CUTS[4]
    f.glow(540, 565, 704, 667, "#086986", 0.65)
    for i in range(7):
        r = 99 + 74 * i + 16 * p
        f.oval(540, 565, r, r, CYAN, 0.26 * (1 - r / 665), 2)
    # A small inspection ROV with twin thrusters and camera.
    y = 515 + 7 * SIN(p * 2.7)
    f.line([(540, y - 61), (540, y - 84), (558, y - 105), (555, y - 137), (537, y - 161)], CYAN, 5)
    f.box(433, y - 57, 214, 36, "#F9BC58", 11)
    f.box(451, y - 20, 178, 88, "#0B2837", 8, CYAN, 6)
    for x in [436, 644]:
        f.oval(x, y + 19, 32, 32, NAVY, 1)
        f.oval(x, y + 19, 32, 32, CYAN, 1, 5)
        for i in range(3):
            a = p * 2 + i * TAU / 3
            f.line([(x, y + 19), (x + 18 * COS(a), y + 19 + 18 * SIN(a))], CYAN, 8)
    f.oval(540, y + 26, 28, 28, CYAN)
    f.oval(540, y + 26, 18, 18, NAVY)
    f.oval(547, y + 19, 6, 6, WHITE)
    f.line([(440, y + 89), (640, y + 89)], CYAN, 7)
    f.text(540, 741, "OPEN DATA  /  FULL AUDIT", 32, CYAN, "mono", "center")
    f.text(540, 877, "57 NOAA Seafloor Maps", 96, WHITE, "display", "center", 932)
    f.text(540, 991, "7 ROV Follow-Up Targets", 96, MINT, "display", "center", 932)
    f.box(69, 1157, 942, 119, "#0E2437", 21, "#34809C", 2)
    f.text(540, 1215, URL, 31, WHITE, "mono", "center", 897)
    f.text(
        540, 1415, "100% Real NOAA BlueTopo Bathymetry · Zero AI B-Roll", 35, "#B4CDDE", "bold", "center", 922
    )
    return f.finish()


def render_frame(t):
    if t < CUTS[0]:
        image = myth(t)
    elif t < CUTS[2]:
        image = cutaway(t, t >= CUTS[1])
    elif t < CUTS[3]:
        if t >= CUTS[2] + 0.50:
            image = survey(t)
        else:
            # Wipe between two live frames, preserving the watermark above both.
            y = round((H + 96) * smooth((t - CUTS[2]) / 0.50)) - 48
            image = survey(t, visible_bottom=y - 18)
            if y < H:
                box = (0, max(y, 0), W, H)
                image.paste(cutaway(t, True, visible_top=y + 18).crop(box), box)
            draw = ImageDraw.Draw(image, "RGBA")
            for k in range(-45, 46):
                draw.line((0, y + k, W, y + k), fill=(25, 231, 255, round(209 * math.exp(-abs(k) / 12))))
            draw.line((0, y, W, y), fill="#DCFFFF", width=5)
            if 60 < y < 174:
                draw.rounded_rectangle((810, 94, 1025, 144), radius=10, fill=(6, 13, 26, 225))
    elif t < CUTS[4]:
        image = audit(t)
    else:
        image = closer(t)
    color = "#526273" if CUTS[3] <= t < CUTS[4] else "#93A8BB"
    ImageDraw.Draw(image).text(
        (round(0.935 * W), round((1 - 0.945) * H)),
        "@rpinho_sci",
        font=font("bold", 27),
        fill=color,
        anchor="rt",
    )
    return image


def pixels(t):
    return render_frame(t).tobytes()


def ordered_frames(times, workers):
    """Bound the queue of RGB frames even when ffmpeg is slower than rendering."""
    if workers == 1:
        yield from map(pixels, times)
        return
    with ProcessPoolExecutor(max_workers=workers) as pool:
        pending = deque()
        for t in times:
            pending.append(pool.submit(pixels, t))
            if len(pending) >= workers * 2:
                yield pending.popleft().result()
        while pending:
            yield pending.popleft().result()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--audio", type=Path, default=HERE / "vo_charon_lufs16.wav")
    ap.add_argument("--out", type=Path, default=HERE / "blue_holes_cinema_v2_9x16.mp4")
    ap.add_argument("--duration", type=float, default=27.90)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--keyframes-only", action="store_true", help="Write the six QC PNGs and skip encoding")
    args = ap.parse_args()
    if args.fps < 1 or args.workers < 1 or not math.isfinite(args.duration) or args.duration <= 0:
        ap.error("duration, fps and workers must be positive")
    if args.keyframes_only:
        folder = args.out.parent / (args.out.stem + "_keyframes")
        folder.mkdir(parents=True, exist_ok=True)
        frames = ordered_frames(PREVIEWS, min(args.workers, len(PREVIEWS)))
        for t, raw in zip(PREVIEWS, frames):
            dest = folder / f"t_{t:04.1f}s.png"
            Image.frombytes("RGB", (W, H), raw).save(dest, compress_level=3)
            print(dest, flush=True)
        return
    if not args.audio.is_file():
        ap.error(f"Missing narration: {args.audio}")
    if args.out.resolve() in (args.audio.resolve(), TILE.resolve(), Path(__file__).resolve()):
        ap.error("Choose an output distinct from the renderer and its inputs")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    count = math.ceil(args.duration * args.fps)
    times = (i / args.fps for i in range(count))
    # Write the finished file only after a successful encode. Padding starts at
    # the last narration sample (24.67 s), leaving the remainder silent.
    with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
        target = Path(tmp) / "render.mp4"
        cmd = [
            "ffmpeg",
            "-nostdin",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{W}x{H}",
            "-framerate",
            str(args.fps),
            "-i",
            "pipe:0",
            "-i",
            str(args.audio),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-af",
            "apad",
            "-t",
            str(args.duration),
            "-c:v",
            "libx264",
            "-crf",
            "17",
            "-preset",
            "medium",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-movflags",
            "+faststart",
            str(target),
        ]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
            for i, raw in enumerate(ordered_frames(times, min(count, args.workers)), 1):
                encoder.stdin.write(raw)
                if i % 100 == 0 or i == count:
                    print(f"Rendered {i}/{count}", flush=True)
            encoder.stdin.close()
            if encoder.wait():
                raise subprocess.CalledProcessError(encoder.returncode, cmd)
        target.replace(args.out)
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
