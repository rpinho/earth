"""Render and check the narrated Kilauea replay.

Run .venv/bin/python video/render_kilauea_9x16_v2.py from the project root.
The rotating relief, lava and building are illustrative. Both time series and
the scorecard come from the local study files.
"""
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from importlib.util import find_spec
import json
import math
import multiprocessing as mp
import os
from pathlib import Path
import subprocess
import time

import numpy as np
import pandas as pd
from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / 'results'
MOVIE = HERE / 'kilauea_ep59_9x16_v2.mp4'
VOICE = HERE / 'vo_charon_v2_norm.wav'
FONTDIR = Path(find_spec('matplotlib').origin).parent / 'mpl-data/fonts/ttf'
W, H, FPS, N = 1080, 1920, 30, 1209
CUTS = (0, 14., 23., 32.2, 40.28)
FADE = .35
STILLS = (3., 10., 18.5, 27.5, 36.)
NAVY, GRID, WHITE = '#060D1A', '#0F2544', '#F8FAFC'
BLUE, ICE, GOLD = '#38BDF8', '#7DD3FC', '#F59E0B'
MINT, RED, CYAN = '#45EDB4', '#FF7676', '#54DBFF'
PALE, DIM, RULE = '#B2D0E8', '#80A3BF', '#244265'
BLACK = (0, 0, 0)

YVENT, RISE = 1200, 665
SAFE = (75, 80, 1005, 1840)

def series(table, key):
    return table[table.window_id == key].sort_values('rel_min').set_index('rel_min')


class Data:
    def __init__(self):
        ground = pd.read_csv(RESULTS / 'waveforms_5min_40windows.csv')
        satellite = pd.read_csv(RESULTS / 'goes18_fdcf_40windows.csv')
        summary = json.loads((RESULTS / 'summary_metrics.json').read_text())
        self.delay = summary['goes_scan_buffer_min']
        # Same trailing pitch proxy as scripts/02_causal_analysis.py.
        ground['ratio'] = ground.seis_rsam_5_15_um_s / (ground.seis_rsam_1_5_um_s + 1e-9)

        def pitch(wid):
            return series(ground, wid).ratio.rolling(6, min_periods=3).median().dropna()

        def heat(wid):
            return series(satellite, wid).frp_sum_mw

        self.pitch = pitch('EP59')
        self.heat = heat('EP59')
        assert self.pitch.index.tolist() == list(range(-705, 181, 5))
        assert self.heat.index.tolist() == list(range(-180, 181, 10))
        assert self.heat.idxmax() == 90
        assert series(ground, 'EP59').loc[0, 'utc_end'].startswith('2026-12-28T16:15')

        # Recompute the chronological test. Freeze the rule on 15 pairs,
        # then advance each later pair in five-minute steps with the scan delay.
        table = pd.read_csv(RESULTS / 'window_features_causal.csv')
        train, test = table[table.ep <= 54], table[table.ep >= 55]
        assert (len(train), len(test), test.label.sum()) == (30, 10, 5)
        features = train[['seis_hflf_pre_max', 'goes_pre_log']].to_numpy()
        mean, scale = features.mean(axis=0), features.std(axis=0)

        def score(values):
            return ((values - mean) / scale).mean(axis=1)

        threshold = score(features)[train.label == 0].max()
        strength_limit = train[train.label == 0].seis_rsam_pre_max.max()
        assert not (test[test.label == 1].seis_rsam_pre_max > strength_limit).any()
        leads = {}
        for row in test.itertuples():
            p = pitch(row.window_id).loc[:-5].cummax()
            h = heat(row.window_id).fillna(0).cummax()
            h.index = h.index + self.delay
            known = h.reindex(p.index, method='ffill').fillna(0)
            hits = score(np.column_stack([p, np.log1p(known)])) > threshold
            if hits.any():
                leads[row.window_id] = -int(p.index[hits][0])
        assert set(leads) == {f'EP{i}' for i in range(55, 60)}, leads
        self.lead = leads['EP59']
        assert (min(leads.values()), self.lead) == (105, 165), leads


def ease(x):
    x = min(1., max(0., x))
    return x*x*(3-2*x)


@lru_cache(None)
def rgb(c):
    return ImageColor.getrgb(c) if isinstance(c, str) else c


def mix(a, b, f):
    return tuple(round(i+(j-i)*f) for i, j in zip(rgb(a), rgb(b)))


@lru_cache(None)
def font(size, bold=True):
    return ImageFont.truetype(str(FONTDIR / ('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')), size)


def circle(d, x, y, r, fill=None, edge=None, width=1):
    d.ellipse((x-r, y-r, x+r, y+r), fill, edge, width)


def dashed(d, x, y, end, c, vertical=False, step=20, width=2):
    for a in range(round(y if vertical else x), round(end), step):
        b = min(a+step*.55, end)
        d.line((x, a, x, b) if vertical else (a, y, b, y), c, width)


@lru_cache(None)
def paper():
    im = Image.new('RGB', (W, H), NAVY)
    y, x = np.ogrid[80:1841, 75:1006]
    fade = np.clip(np.minimum(465-abs(x-540), 880-abs(y-960))/85, 0, 1)
    mesh = ((x-540) % 48 == 0) | ((y-960) % 48 == 0)
    cross = ((x-540) % 144 == 0) & ((y-960) % 144 == 0)
    light = np.exp(-((x-580)/440)**2-((y-800)/800)**2)
    tone = fade*(.32*light + .44*mesh + 1.1*cross)
    im.paste(Image.fromarray((rgb(NAVY)+tone[..., None]*(np.array(rgb(GRID))-rgb(NAVY))).astype('uint8')), (75, 80))
    return im


def bloom(im, layer, radius=5, strength=.6):
    """Add a soft light pass at reduced resolution and preserve the thin core."""
    small = layer.reduce(4).filter(ImageFilter.GaussianBlur(radius/4))
    glow = small.point([min(255, round(i*strength)) for i in range(256)]*3)
    return ImageChops.add(im, glow.resize(im.size, Image.Resampling.BILINEAR))


class Frame:
    def __init__(self, opacity=1.):
        self.opacity = opacity
        self.im = paper().copy()
        self.d = ImageDraw.Draw(self.im)
        self.boxes = []

    def label(self, x, y, s, size, col=WHITE, align='l', bold=True, limit=920, track=0):
        """Anchor on visible ink. Check safe area and all type intersections."""
        while True:
            f = font(size, bold)
            a, b, r, bot = f.getbbox(s)
            width = r-a
            if track:
                width = math.ceil(sum(f.getlength(ch) for ch in s) + track*(len(s)-1))
            if width <= limit:
                break
            size -= 1
        x = round(x-{'l': 0, 'c': .5, 'r': 1}[align]*width)
        box = (x, round(y), x+width, round(y)+bot-b)
        assert 75 <= x and box[2] <= 1005 and 80 <= y and box[3] <= 1840, (s, box)
        for (l, t, rt, bottom), other in self.boxes:
            assert x >= rt or box[2] <= l or y >= bottom or box[3] <= t, (s, other, box)
        self.boxes.append((box, s))
        if self.opacity <= 0:
            return box
        if self.opacity < 1:
            col = mix(NAVY, col, self.opacity)
        if track:
            for ch in s:
                self.d.text((round(x)-a, y-b), ch, col, f)
                x += f.getlength(ch)+track
        else:
            self.d.text((x-a, y-b), s, col, f)
        return box

    def light(self, layer, radius=8, gain=.8):
        self.im = ImageChops.add(bloom(self.im, layer, radius, gain), layer)
        self.d = ImageDraw.Draw(self.im)

    def header(self, title):
        self.label(93, 140, title, 68, limit=893)
        self.d.line((95, 230, 985, 230), RULE, 2)
        self.d.line((95, 230, 220, 230), BLUE, 3)

    def chrome(self, t):
        d = self.d
        for x, dx in [(77, 1), (1003, -1)]:
            for y, dy in [(82 if dx == 1 else 121, 1), (1837, -1)]:
                d.line((x+dx*17, y, x, y, x, y+dy*17), '#477B9B', 2)
        d.line([(99+5*i, 102+h) for i, h in enumerate((0,0,-4,7,-14,13,-8,3,0,0))], BLUE, 3)
        self.label(162, 86, 'KILAUEA   /   EPISODE 59', 26, ICE, track=3)
        self.label(1000, 85, '@rpinho_sci', 25, mix(NAVY, '#A1D9F2', .62), 'r', False)
        for a, b in zip(CUTS, CUTS[1:]):
            l, r = 97+886*a/CUTS[-1], 97+886*b/CUTS[-1]-6
            d.line((l, 1816, r, 1816), RULE, 5)
            if t >= a:
                d.line((l, 1816, min(r, 97+886*t/CUTS[-1]), 1816), BLUE, 5)


def terrain(t):
    """Orthographic turntable. Paint back wall to floor to front wall.

    The azimuthal roughness and the radial cuts rotate together. Sample in
    camera order so the front lip occludes the floor even at a low pitch.
    """
    high = Image.new('RGB', (1840, 1230))
    d = ImageDraw.Draw(high)
    theta = t*.245+.4
    elevation = .46 + .05*math.sin(t*.47)
    radius = np.linspace(.08, 1, 47)[:, None]
    n = 112
    for side in (-1, 1):
        da = math.pi/n
        # Keep the mesh meridians attached to the rock as the view rotates.
        shift = theta*side
        view = np.r_[0, np.arange(n)*da+shift%da, math.pi][None, :]
        first = math.floor(shift/da)
        a = side*view-theta
        r = radius if side > 0 else radius[::-1]
        rim = .61+.034*np.sin(3*a)+.037*np.cos(a*5+.8)+.023*np.sin(a*8)
        wall = 1/(1+np.exp(-(r-rim+.072)*38))
        rough = (19*np.cos(a*3-2*r)+13*np.sin(a*7+4*r)+9*np.cos(12*a-7*r)
                 + 6*np.sin(23*a+9*r)+4*np.sin(37*a-r*13)+6*np.sin(49*r+3*a))
        height = (102+rough*1.25)*wall - 176*np.maximum(r-rim, 0) + 6*np.sin(32*r+a*4)
        height += 7*np.cos(8*a+r*6)*r + 19*np.exp(-((r-.205)/.045)**2)
        # Elliptical, asymmetric footprint with a scalloped perimeter.
        rho = r*407*(1+.036*np.sin(3*a)+.034*np.cos(5*a)+.014*np.sin(11*a)+.041*np.cos(2*a))
        x = 540+rho*np.cos(view)
        y = YVENT+side*rho*np.sin(view)*np.sin(elevation)-height*np.cos(elevation)
        pts = np.stack(((x-80)*2, (y-880)*2), axis=-1).round().astype(int).tolist()
        prev = None
        for j, row in enumerate(pts):
            rr = r[j, 0]
            ridge = math.exp(-((rr-.64)/.16)**2)
            light = .25+.62*ridge+.18*math.cos(rr*19)**2
            if j % 5 == 0:
                light += .14
            ink = mix('#0A5187', ICE, min(1., light))
            if prev:
                d.polygon([tuple(p) for p in prev+row[::-1]], mix('#061329', '#093F62', .24+.4*ridge))
                stride = 2 if rr>.32 else 4
                for k in range(1+first%stride, n+1, stride):
                    d.line((*prev[k], *row[k]), mix('#0A4770', BLUE, light*.8), 2)
            if side == 1 and j == len(pts)-1:
                for drop in (95, 75, 55, 35, 15):
                    d.line([(u, v+drop) for u,v in row], mix('#062441', BLUE, .57-drop*.005), 2)
                for u,v in row[1+first%3::3]:
                    d.line((u,v,u,v+96), '#0D5789', 2)
            d.line([tuple(p) for p in row], ink, 3 if j%5 == 0 else 2)
            prev = row
    return high.resize((920, 615), Image.Resampling.LANCZOS)


@lru_cache(None)
def ejecta():
    # Fixed launches, advanced by time instead of a per-frame random texture.
    rng = np.random.default_rng(59)
    n = 2550
    h = np.clip(rng.beta(2.3, 1.75, n), .025, 1)
    h[:280] = 1-rng.random(280)**2*.07
    spread = rng.normal(size=n)*(28+38*(1-h))
    return (rng.random(n), h, np.clip(spread, -111, 111),
            rng.uniform(-1, 1, n), rng.uniform(.85, 1.15, n), rng.random(n))


def fountain(t, height):
    flame = Image.new('RGB', (520, 770))
    d = ImageDraw.Draw(flame)
    p, h, vx, vz, speed, temp = ejecta()
    age = (t*speed/(1.95*np.sqrt(h))+p) % 1
    up = 4*age*(1-age)
    alt = height*h*up
    x = 260+vx*age*1.82+vz*9+np.sin(t*5-alt*.017+vz*2)*alt*.019
    y = 700-alt+vz*age*24*(1-up)
    dx = vx*.021/np.sqrt(h)
    dy = -height*.052*np.sqrt(h)*(1-2*age)
    # Add short, velocity-aligned streaks with cooler falling spatter.
    colors = ['#9B2711', '#E1430C', '#FF7808', GOLD, '#FFCA51', '#FFF3AE']
    c = np.clip(2+temp*3.7-2.3*age-np.abs(vx)/76, 0, 5).astype(int)
    widths = np.where(age>.55, 1+temp*2, 2+temp*3).astype(int)
    paths = np.stack([x, y, x+dx, y+dy, c, widths], 1).astype(int).tolist()
    for u, v, u2, v2, color, w in paths:
        d.line((u, v, u2, v2), colors[color], w)
    for j in range(17):
        u = np.arange(0, 1, .013)
        length = height*(.48+.24*math.sin(j*6.9+t*4)+.21*math.cos(j*5+t*3))
        xx = 260+(j-8)*1.7*(1+2*u)+u*(10*np.sin(8*u+j+t*4)+5*np.sin(28*u-j-t*6))
        d.line(list(zip(xx.tolist(), (700-u*length).tolist())), colors[5-j%4], 3+j%3)
    for j in range(22):
        v = j/22
        a = np.linspace(0, 2*np.pi, 120)
        rad = 85*v*(1+.08*np.sin(7*a+t*4)+.12*np.cos(3*a-t*2))
        d.line(list(zip((260+rad*np.cos(a)).tolist(), (700+.27*rad*np.sin(a)).tolist())),
               colors[5-int(j*.17)-j%2], 2)
    glow = bloom(flame, flame, 8, .72)
    return bloom(bloom(glow, flame, 25, .66), flame, 65, .65)


def skyscraper(f):
    """Seventy 11-foot floors on the same ruler as the fountain."""
    d = f.d
    step = 11 * RISE / 885
    top = round(YVENT - 70 * step)
    # Setbacks and three lit elevations. Keep the windows fixed during rotation.
    for floor in range(70):
        y = round(YVENT - floor * step)
        y2 = round(YVENT - (floor+1) * step)
        inset = 8 * sum(floor >= k for k in (8, 54, 63, 68))
        l, r = 769 + inset, 913 - inset
        d.rectangle((l, y2, r, y), '#081D32', '#23517B', 1)
        d.rectangle((l+2, y2+1, 867-inset, y-1), '#113857')
        for u in range(l+7, r-4, 10):
            ink = '#6CACCF' if (u*7 + floor*17) % 13 < 4 else '#285883'
            d.rectangle((u, y2+2, u+4, y-3), ink)
        for u in (l, 867-inset, r):
            d.line((u, y2, u, y), '#64ADD5', 2)
        if floor % 10 == 0:
            d.line((917, y, 946, y), ICE, 2)
    d.line((743, YVENT, 966, YVENT), ICE, 3)
    d.line((792, top, 946, top), ICE, 3)
    f.label(840, top-46, '70 STORIES', 27, ICE, 'c')


def opening(f, alert):
    if alert:
        panel = Image.new('RGB', (924, 268))
        d = ImageDraw.Draw(panel)
        d.rounded_rectangle((19, 20, 905, 244), 28, '#032021', '#229677', 3)
        d.line((307, 21, 617, 21), MINT, 4)
        f.im.paste(ImageChops.add(f.im.crop((78, 239, 1002, 507)),
                                  bloom(panel, panel, 15, .6)), (78, 239))
        f.label(540, 292, '2 HR 45 MIN', 86, MINT, 'c')
        f.label(540, 379, 'EARLY WARNING', 47, WHITE, 'c', track=5)
        f.label(540, 441, 'TWO FREE PUBLIC SIGNALS · PAST DATA REPLAY', 29, CYAN, 'c',
                limit=831)
        f.label(144, 555, '885 FT', 39, '#FFD27A')
        f.label(540, 1599, 'DEC 28, 2026', 49, WHITE, 'c', track=3)
        f.label(540, 1696, '2h DURATION  ·  23,000 FT ASH PLUME', 42, ICE, 'c', limit=875)
    else:
        f.label(540, 302, '885 FT', 188, WHITE, 'c')
        f.label(540, 1587, 'TALLER THAN A', 40, ICE, 'c', track=5)
        f.label(540, 1677, '70-STORY SKYSCRAPER', 70, WHITE, 'c', limit=887)


def scene_one(f, t, data):
    f.header('KILAUEA LAVA FOUNTAIN')
    layer = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(layer)
    for r in (396, 415, 423):
        d.ellipse((540-r, 1285-r*.554, 540+r, 1285+r*.554), outline='#134365', width=2)
    for i in range(144):
        a = i * math.pi / 72
        q = 443 if i % 6 == 0 else 430
        d.line((540+423*math.cos(a), 1285+235*math.sin(a),
                540+q*math.cos(a), 1285+q*.554*math.sin(a)), '#256389', 2)
    model = terrain(t)
    layer.paste(model, (80, 880), model.convert('L').point(lambda v: min(255, v*32)))
    f.light(layer, 6, .58)
    rect = (280, 500, 800, 1270)
    f.im.paste(ImageChops.add(f.im.crop(rect), fountain(t, RISE)), rect)
    d = f.d
    skyscraper(f)
    for u, sign in [(114, 1), (966, -1)]:
        d.line((u, YVENT-RISE, u, YVENT), '#285679', 2)
        for k in range(46):
            y = YVENT - k*RISE/45
            d.line((u, y, u+sign*(20 if k%5 == 0 else 9), y), '#457A9D', 2)
        circle(d, u, YVENT-RISE, 6, '#FFCC66')
    d.line((114, YVENT-RISE, 966, YVENT-RISE), GOLD, 3)
    d.line((97, 1552, 983, 1552), RULE, 2)
    change = ease((t-6)/.55)
    if 0 < change < 1:
        # Local dissolve. Keep the same crater and advancing particles throughout.
        base = f.im.copy()
        f.opacity = ease(1-2*change)
        opening(f, False)
        first = f.im
        f.im, f.d, f.boxes = base, ImageDraw.Draw(base), []
        f.opacity = ease(2*change-1)
        opening(f, True)
        f.opacity = 1.
        f.im = Image.blend(first, f.im, change)
        f.d = ImageDraw.Draw(f.im)
    else:
        opening(f, change == 1)


def plot(f, layer, values, area, domain, maximum, color, until, width=4):
    """Clip a real time series at a moving cursor. No out-of-range extrapolation."""
    left, top, right, bottom = area
    start, end = domain
    x = left + (values.index.to_numpy()-start)*(right-left)/(end-start)
    y = bottom-values.to_numpy()*(bottom-top)/maximum
    assert min(y) >= top and max(y) <= bottom
    count = values.index.searchsorted(until, side='right')
    if not count:
        return
    pts = list(zip(x[:count].tolist(), y[:count].tolist()))
    d = ImageDraw.Draw(layer)
    if count < len(y):
        u = left+(until-start)*(right-left)/(end-start)
        pts.append((u, float(np.interp(u, x, y))))
    # Fade the area under each curve toward its own baseline.
    bounds = (left, top-4, right+1, bottom+1)
    mask = Image.new('L', (right-left+1, bottom-top+5))
    path = [(u-left, v-top+4) for u,v in pts]
    ImageDraw.Draw(mask).polygon(path+[(path[-1][0], bottom-top+4), (path[0][0], bottom-top+4)], 255)
    gradient = Image.linear_gradient('L').resize(mask.size).point(lambda i: 76-i*.26)
    f.im.paste(rgb(color), bounds, ImageChops.multiply(mask, gradient))
    d.line(pts, color, width, joint='curve')
    if count < len(x):
        circle(d, *pts[-1], 7, WHITE)


def scene_two(f, t, data):
    f.header('MONDAY · DEC 28, 2026')
    elapsed = t-CUTS[1]
    # Accelerate the long approach and slow down around the warning and peak.
    now = np.interp(elapsed, [0, 1.55, 1.88, 3.15, 4.45, 7.45], [-720, -180, -165, 0, 90, 180])
    left, right = 144, 936

    def tx(minute):
        return left + (right-left)*(minute+720)/900

    d = f.d
    layer = Image.new('RGB', (W, H))
    ld = ImageDraw.Draw(layer)
    for i, (name, subtitle, values, ceiling, c) in enumerate([
            ('GROUND HUM PITCH', 'How fast the ground vibrates', data.pitch, 1.2, CYAN),
            ('WEATHER SATELLITE HEAT CAMERA', 'Spots early crater lava from space',
             data.heat, 18000, '#FFB12D')]):
        y = 272 + i*700
        d.rounded_rectangle((96,y,984,y+664), 23, '#081A2E', RULE, 2)
        d.line((132,y+1,312,y+1), c, 4)
        f.label(132, y+39, name, 52, c, limit=820)
        f.label(132, y+112, subtitle, 39, WHITE, bold=False, limit=814)
        if i == 0:
            f.label(132, y+167, '(rises before tall fountains)', 35, PALE, bold=False)
        top, bottom = y+306, y+567
        if i:
            top -= 54
        for j, tick in enumerate(('−12h','−9h','−6h','−3h','0','+3h')):
            x = tx(-720+j*180)
            d.line((x,top,x,bottom), RULE, 1)
            f.label(x, bottom+33, tick, 29, PALE, 'c')
        for j in range(5):
            v = top+(bottom-top)*j/4
            d.line((left,v,right,v), RULE, 2 if j == 4 else 1)
        for m, col, tag, anchor, align in [
                (-data.lead, MINT, '−2h 45m ALERT', tx(-data.lead)-14, 'r'),
                (0, '#FFCF73', 'T=0 TALL FOUNTAIN', 958, 'r')]:
            x = tx(m)
            active = now >= m
            f.label(anchor, top-66, tag, 29, col if active else mix(NAVY,col,.72),
                    align, limit=304)
            if active:
                ld.line((x,top-14,x,bottom+8), col, 3)
                ld.polygon([(x-9,top-18),(x+9,top-18),(x,top-4)], col)
            else:
                dashed(d, x, top-14, bottom+8, mix(NAVY,col,.6), True)
        if now < 180:
            d.line((tx(now),top,tx(now),bottom), '#5983A0', 2)
        plot(f, layer, values, (left,top,right,bottom), (-720,180), ceiling, c, now, 5)
        if i:
            # The first available satellite observation is at -3h. Place labels
            # in the unsampled interval, without inventing a zero baseline.
            for m, caption, v in [(values.index[0], 'Early lava glow (−3h)', bottom-110),
                                   (values.idxmax(), 'Peak heat during fountain', top+37)]:
                if now < m:
                    continue
                x, z = tx(m), bottom-values.loc[m]*(bottom-top)/ceiling
                b = f.label(165, v, caption, 32, '#FFDB8E', limit=425)
                ld.line((166, b[3]+14, b[2]+6, b[3]+14, x, z), '#AE7522', 2)
                circle(ld, x, z, 10, BLACK, c, 4)
                circle(ld, x, z, 3, WHITE)
    f.light(layer, 8, .82)
    f.label(103, 1717, 'REPLAY', 32, ICE, track=4)
    h, m = divmod(abs(round(now)), 60)
    when = 'BEFORE' if now < 0 else 'AFTER'
    stamp = f'{h}h {m:02d}m {when} START' if h or m else 'TALL FOUNTAIN STARTS'
    f.label(976, 1709, stamp, 45, WHITE, 'r', limit=657)


def dial(d, cx, cy, r, angle, col):
    circle(d, cx, cy, r, '#06182A', '#246280', 3)
    for k in range(60):
        a = k*math.pi/30
        u, v = math.sin(a), -math.cos(a)
        s = r-(22 if k%5 == 0 else 14)
        d.line((cx+s*u,cy+s*v,cx+(r-9)*u,cy+(r-9)*v),
               ICE if k%5 == 0 else '#21547B', 3 if k%5 == 0 else 2)
    if angle > 0:
        d.arc((cx-r,cy-r,cx+r,cy+r), -90, angle-90, col, 5)
    for degrees, length, width in [(angle/12, r*.39, 8), (angle, r*.63, 5)]:
        a = math.radians(degrees)
        d.line((cx,cy,cx+math.sin(a)*length,cy-math.cos(a)*length), col, width)
    circle(d,cx,cy,8,WHITE)


def scene_three(f, t, data):
    elapsed = t-CUTS[2]
    d = f.d
    f.label(98, 158, 'BUILT ON FIRST 15 FOUNTAINS', 48, ICE, limit=882)
    circle(d, 111, 257, 10, MINT)
    f.label(147, 231, 'TESTED ON NEXT 5', 73, WHITE, limit=834)
    d.line((98, 323, 982, 323), RULE, 2)
    layer = Image.new('RGB', (W,H))
    ld = ImageDraw.Draw(layer)
    for i, (score, line) in enumerate([('5 / 5','FOUNTAINS CAUGHT'), ('0 / 5','FALSE ALARMS')]):
        y = 386+i*289
        f.label(95, y+13, score, 135, MINT, limit=369)
        f.label(487, y+14, line, 45, WHITE, limit=497)
        for k in range(5):
            x, v = 522+k*105, y+122
            bright = ease((elapsed-.28-i*.9-k*.135)/.37)
            # Highlight the calm days in turn as the voice returns to them.
            if i:
                wave = math.exp(-((elapsed-6.6-k*.32)/.36)**2)
                circle(ld, x, v, 34+9*wave, edge=mix(BLACK,MINT,.84*wave), width=3)
            circle(d, x, v, 32, '#082632', mix(RULE, MINT, .4+.6*bright), 3)
            color = mix('#135052', MINT, bright)
            if i == 0:
                ld.line((x-15,v,x-4,v+11,x+16,v-12), color, 6, joint='curve')
            else:
                ld.line((x-13,v,x+13,v), color, 6)
        if i:
            f.label(487, y+189, 'On 5 separate calm days', 36, PALE, bold=False, limit=496)
        else:
            d.line((98, y+225, 982, y+225), RULE, 2)
    # The hands sweep to Monday's lead time as the narrator gives the minimum.
    d.rounded_rectangle((98, 966, 982, 1317), 44, '#092537', '#227C80', 3)
    dial(d, 251, 1143, 112, 6*data.lead*ease((elapsed-1.8)/2.4), MINT)
    f.label(411, 1015, 'AT LEAST', 33, ICE, track=4)
    f.label(406, 1073, '1 HR 45 MIN', 80, MINT, limit=546)
    f.label(411, 1162, 'EARLY ON EVERY TEST', 40, WHITE, limit=541)
    d.line((411, 1222, 944, 1222), '#265563', 2)
    f.label(411, 1252, '2 HR 45 MIN ON MONDAY', 32, ICE, limit=539)
    for i, (label, result, c) in enumerate([
            ('Ground pitch + satellite heat', '5 / 5 CAUGHT', MINT),
            ('Ground shaking strength alone', 'FAILED', RED)]):
        y = 1408+201*i
        f.label(99, y, label, 39, WHITE, limit=610)
        f.label(981, y, result, 37, c, 'r', limit=259)
        for j in range(5):
            x = 100+179*j
            b = (x,y+80,x+163,y+137)
            d.rounded_rectangle(b, 8, mix(NAVY, c, .09), mix(NAVY,c,.54), 2)
            if i == 0:
                p = ease((elapsed-1.3-j*.28)/.45)
                if p:
                    ld.rounded_rectangle((x+1,y+81,x+162,y+136), 8, mix(BLACK,c,.67*p))
                    ld.line((x+9,y+81,x+154,y+81), mix(BLACK,c,p), 3)
            else:
                for direction in [-1, 1]:
                    ld.line((x+70,y+109-11*direction,x+92,y+109+11*direction), c, 4)
    f.light(layer, 12, .72)


def symbol(d, x, y, i, c, t):
    """Draw the observatory, a mountain trail and a running clock."""
    if i == 2:
        dial(d, x, y, 89, (t*48)%360, c)
        return
    circle(d, x, y, 95, '#071A2A', mix(BLACK,c,.38), 2)
    for k in range(32):
        a = k*math.pi/16
        u, v = math.cos(a), math.sin(a)
        d.line((x+95*u,y+95*v,x+103*u,y+103*v), mix(BLACK,c,.67), 2)
    if i == 0:
        for sign in (-1,1):
            d.line([(x+u, y+sign*39*math.cos(u*math.pi/144)) for u in range(-72,73)],
                   c, 5, joint='curve')
        pupil = x+8*math.sin(t*2)
        circle(d, pupil, y, 26, None, c, 4)
        circle(d, pupil, y, 11, WHITE)
        d.line((x,y-69,x,y-53), c, 4)
        for sign in (-1,1):
            d.line((x+sign*40,y-58,x+sign*32,y-45), c, 4)
    else:
        d.line((x-75,y+30,x-25,y-42,x-1,y-3,x+28,y-55,x+74,y+23), c, 5, joint='curve')
        d.line((x-38,y-24,x-25,y-14,x-15,y-24), c, 3)
        d.line((x+12,y-26,x+27,y-15,x+41,y-31), c, 3)
        d.line((x-50,y+60,x+22,y+30,x-15,y+16,x+9,y+6), c, 5, joint='curve')


def scene_four(f, t, data):
    f.header('WHY IT MATTERS')
    layer = Image.new('RGB', (W,H))
    ld = ImageDraw.Draw(layer)
    cards = [
        (BLUE, ('KILAUEA ALREADY', 'HAS 24/7 WATCH'),
         ('USGS scientists warned', 'even earlier here.')),
        (MINT, ('THE GOAL:', 'LESS-WATCHED', 'VOLCANOES'),
         ('Free automatic alerts to help', 'crews clear trails and roads.')),
        ('#FFBE52', ('NEXT STEP:', 'NONSTOP LIVE TRIAL'),
         ('Replaying past data is', 'not a live forecast.'))]
    for i, (c, title, body) in enumerate(cards):
        y = 287+i*460
        begin, end = (32.2, 34.4, 37.85, 41.)[i:i+2]
        active = ease((t-begin+.25)/.55)*ease((end+.25-t)/.55)
        d = f.d
        d.rounded_rectangle((97,y,983,y+411), 28, '#081B30', mix(RULE,c,.18+.66*active), 3)
        ld.line((135,y+1,307,y+1), c, 4)
        d.line((357,y+61,357,y+350), RULE, 2)
        symbol(ld, 229, y+204, i, c, t)
        size = min(53, int(560*100/max(font(100).getlength(line) for line in title)))
        for j, line in enumerate(title):
            f.label(391, y+(42 if i == 1 else 66)+j*62, line, size, c, limit=564)
        for j, line in enumerate(body):
            f.label(391, y+(248 if i == 1 else 219)+j*57, line, 40, WHITE, bold=False, limit=559)
        if active:
            pulse = min(1, max(0, (t-begin)/(end-begin)))
            ld.line((134,y+409,134+810*pulse,y+409), mix(BLACK,c,active*.8), 3)
    f.light(layer, 10, .68)
    f.d.line((97,1672,983,1672), RULE, 2)
    f.label(540, 1700, 'Primary Data:', 30, DIM, 'c')
    f.label(540, 1750, 'USGS · EarthScope · NOAA Weather Satellite', 37, ICE, 'c', limit=884)


SCENES = (scene_one, scene_two, scene_three, scene_four)


def frame_at(index, data):
    t = index/FPS
    scene = sum(t >= c for c in CUTS[1:-1])
    f = Frame()
    for j, cut in enumerate(CUTS[1:-1]):
        if abs(t-cut) < FADE/2:
            # Crossfade the graphics continuously. Stagger the lettering to
            # keep the outgoing and incoming titles from printing over each other.
            u = (t-cut)/FADE+.5
            a, b = Frame(ease(1-2*u)), Frame(ease(2*u-1))
            SCENES[j](a, t, data)
            SCENES[j+1](b, t, data)
            f.im = Image.blend(a.im, b.im, ease(u))
            f.d = ImageDraw.Draw(f.im)
            break
    else:
        SCENES[scene](f, t, data)
    f.chrome(t)
    # No bright marks may touch the crop. Trim the remaining soft bloom.
    l, top, r, bottom = SAFE
    for box in ((0,0,l,H),(r+1,0,W,H),(l,0,r+1,top),(l,bottom+1,r+1,H)):
        assert max(v for _, v in f.im.crop(box).getextrema()) < 55, (index, box)
        f.im.paste(rgb(NAVY), box)
    return f.im


def worker_init(buffer, data):
    global pixels, records
    pixels = np.frombuffer(buffer, dtype=np.uint8).reshape(-1,H,W,3)
    records = data


def render_into(index, slot):
    pixels[slot] = np.asarray(frame_at(index, records))


def render():
    start = time.monotonic()
    data = Data()
    jobs = min(8, max(1, (os.cpu_count() or 4)//2))
    slots = jobs*2
    ctx = mp.get_context('spawn')
    # A bounded ring keeps RGB frames out of inter-process message queues.
    buffer = ctx.RawArray('B',slots*H*W*3)
    frames = np.frombuffer(buffer,dtype=np.uint8).reshape(slots,-1)
    command = ['ffmpeg','-hide_banner','-loglevel','error','-y',
               '-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0',
               '-i',str(VOICE),'-map','0:v','-map','1:a','-c:v','libx264','-preset','fast',
               '-crf','16','-threads','8','-vf','scale=out_color_matrix=bt709,format=yuv420p',
               '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
               '-c:a','aac','-b:a','192k','-movflags','+faststart',str(MOVIE)]
    with ProcessPoolExecutor(jobs,mp_context=ctx, initializer=worker_init,
                             initargs=(buffer,data)) as pool:
        pending = [pool.submit(render_into,j,j) for j in range(slots)]
        with subprocess.Popen(command,stdin=subprocess.PIPE) as ff:
            for index in range(N):
                slot = index%slots
                pending[slot].result()
                ff.stdin.write(frames[slot])
                if index+slots<N:
                    pending[slot] = pool.submit(render_into,index+slots,slot)
                if (index+1)%90==0 or index==N-1:
                    print(f'{index+1:3}/{N} frames in {time.monotonic()-start:.1f}s',flush=True)
            ff.stdin.close()
            if ff.wait():
                raise RuntimeError('ffmpeg encoding failed')


def check_audio():
    """Check the actual waveform for encoder delay or drift across all four beats."""
    from scipy.signal import correlate

    def samples(path):
        raw = subprocess.check_output(['ffmpeg','-v','error','-i',str(path),
                                       '-map','0:a','-ac','1','-ar','48000','-f','f32le','-'])
        return np.frombuffer(raw, dtype='<f4')

    src, dst = samples(VOICE), samples(MOVIE)
    assert len(src) == round(CUTS[-1]*48000) and len(dst) >= len(src)
    for begin, end in zip(CUTS, CUTS[1:]):
        interval = slice(round(begin*48000), round(end*48000))
        a, b = src[interval], dst[interval]
        corr = correlate(b, a, mode='full', method='fft')
        lag = int(corr.argmax()) - len(a) + 1
        similarity = corr.max() / (np.linalg.norm(a)*np.linalg.norm(b))
        print(f'Audio {begin:g}–{end:g} s   lag {lag} samples   correlation {similarity:.5f}')
        assert abs(lag) <= 1 and similarity > .98


def check_frames():
    """Examine every decoded frame. Ignore codec noise and the faint paper grid."""
    timestamps = subprocess.check_output([
        'ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_entries',
        'frame=pts_time','-of','json',str(MOVIE)])
    pts = np.array([float(frame['pts_time']) for frame in json.loads(timestamps)['frames']])
    assert len(pts) == N and np.max(np.abs(pts-np.arange(N)/FPS)) < 1e-6
    cmd = ['ffmpeg','-v','error','-xerror','-i',str(MOVIE),'-map','0:v',
           '-vf','extractplanes=y','-pix_fmt','gray','-f','rawvideo','-']
    bounds = []
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as ff:
        for index in range(N):
            raw = ff.stdout.read(W*H)
            y = np.frombuffer(raw,dtype='uint8').reshape(H,W)
            # Luma 26 is navy. Count the visible foreground at 40 levels above it.
            rows = np.flatnonzero(y.max(axis=1) >= 66)
            cols = np.flatnonzero(y.max(axis=0) >= 66)
            l, r, top, bottom = cols[0], cols[-1], rows[0], rows[-1]
            bounds.append((l,top,r,bottom))
            assert SAFE[0] <= l <= r <= SAFE[2] and SAFE[1] <= top <= bottom <= SAFE[3], (index,bounds[-1])
            assert (bottom-top+1)/H >= .82, (index,bounds[-1])
        assert not ff.stdout.read(1) and ff.wait() == 0
    l, top, r, bottom = np.array(bounds).T
    print(f'{N} decoded frames   x=[{min(l)},{max(r)}]   y=[{min(top)},{max(bottom)}]'
          f'   minimum vertical span {min(bottom-top+1)/H:.2%}')


def verify():
    info = json.loads(subprocess.check_output([
        'ffprobe','-v','error','-show_streams','-of','json',str(MOVIE)]))
    v, a = info['streams']
    assert (v['width'],v['height'],v['codec_name'],v['pix_fmt']) == (W,H,'h264','yuv420p')
    assert int(v['nb_frames']) == N and v['avg_frame_rate'] == f'{FPS}/1'
    assert float(v['start_time']) == float(a['start_time']) == 0
    assert a['codec_type'] == 'audio' and abs(float(a['duration'])-CUTS[-1]) < .001
    assert abs(float(v['duration'])-N/FPS) < .001
    assert 0 <= N/FPS-float(a['duration']) < 1/FPS
    print(f"{MOVIE.name}   {W}×{H}   {v['duration']} s   {a['codec_name']} {a['duration']} s")
    check_audio()
    check_frames()
    out = HERE / 'keyframes_v2'
    out.mkdir(exist_ok=True)
    for t in STILLS:
        subprocess.run(['ffmpeg','-v','error','-y','-ss',f'{t:.1f}','-i',str(MOVIE),
                        '-frames:v','1','-update','1',str(out / f'kilauea_{t:04.1f}s.png')],check=True)


if __name__ == '__main__':
    render()
    verify()
