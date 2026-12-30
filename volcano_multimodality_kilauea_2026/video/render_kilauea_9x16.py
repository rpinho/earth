"""Run with .venv/bin/python video/render_kilauea_9x16.py.

All graphics are drawn from primitives. The terrain and incandescent particles
illustrate the two supplied height estimates, not a DEM or a camera observation.
"""
from concurrent.futures import ProcessPoolExecutor
from decimal import Decimal, ROUND_HALF_UP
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
MOVIE = HERE / 'kilauea_ep59_9x16_v1.mp4'
VOICE = HERE / 'vo_charon_norm.wav'
FONTDIR = Path(find_spec('matplotlib').origin).parent / 'mpl-data/fonts/ttf'
W, H, FPS, N = 1080, 1920, 30, 882
CUTS = (0, 9.1, 15.3, 23.2, N/FPS)
FADE = .35
STILLS = (2., 6.5, 12., 19.5, 26.5)
NAVY, GRID, WHITE = '#060D1A', '#0F2544', '#F8FAFC'
BLUE, ICE, GOLD = '#38BDF8', '#7DD3FC', '#F59E0B'
MINT, RED, VIOLET = '#34D399', '#F87171', '#B39AFF'
PALE, DIM, RULE = '#B2D0E8', '#80A3BF', '#244265'
BLACK = (0, 0, 0)
LF = 'seis_rsam_1_5_um_s'
# Editorial annotations from the supplied USGS revision brief.
CLAIM, REVISION, METRES = 650, 885, 270
YVENT, RISE = 1140, 630


def series(table, key):
    return table[table.window_id == key].sort_values('rel_min').set_index('rel_min')


class Data:
    def __init__(self):
        summary = json.loads((RESULTS / 'summary_metrics.json').read_text())
        self.cohort = summary['cohort']
        self.onset = pd.Timestamp(summary['episode_59']['t0_hst'].removesuffix(' HST'))
        self.etna = summary['etna_case_study']
        self.metrics = [next(row for row in summary['lopo_cv_metrics']
                             if row['modality'].startswith(prefix))
                        for prefix in ('Seismic Naive', 'Infrasound', 'Primary 2-Sensor')]
        self.fusion = self.metrics[-1]
        self.lead = self.fusion['ep59_lead_min']
        w = pd.read_csv(RESULTS / 'waveforms_5min_40windows.csv')
        ep, ctrl = (series(w, k) for k in ('EP59', 'CTRL59'))
        assert ep.seis_sta.eq('RIMD').all() and ctrl.seis_sta.eq('RIMD').all()
        self.loud = [row[LF].loc[:-5] for row in (ep, ctrl)]
        self.hf = (ep.seis_rsam_5_15_um_s / ep[LF]).rolling(6).median().dropna()
        self.heat = series(pd.read_csv(RESULTS / 'goes18_fdcf_40windows.csv'),
                           'EP59').frp_sum_mw / 1000.
        radar = series(pd.read_csv(RESULTS / 'nexrad_phwa_ep59.csv'), 'EP59')
        self.dbz = radar.max_dbz
        self.top = radar.echo_top_20dbz_ft
        self.ramp = None
        etna = RESULTS / 'etna_generalization.csv'
        if etna.exists():
            tremor = series(pd.read_csv(etna), 'ETNA_20250602')[LF]
            # Same persistence criterion as scripts/02_causal_analysis.py.
            self.ramp = (tremor.loc[:-5] / tremor.loc[:-600].median()).rolling(2).min().dropna()
            assert round(self.ramp.max(), 1) == self.etna['pre_max_persist_ratio']
        pre = summary['episode_59']['goes_first_pre_sample']
        assert self.heat.index[0] == pre['rel_min'] == -self.lead-summary['goes_scan_buffer_min']
        assert self.heat.loc[:-1].idxmax() == -20
        assert self.dbz.max() == summary['episode_59']['nexrad_phwa']['during_max_dbz']
        assert self.top.max() == summary['episode_59']['nexrad_phwa']['during_echo_top_20dbz_ft']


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
        self.im = paper().copy()
        self.d = ImageDraw.Draw(self.im)
        self.opacity = opacity
        self.boxes = []

    def label(self, x, y, s, size, col=WHITE, align='l', bold=True, limit=920, track=0):
        """Anchor on visible ink. Check safe area and all type intersections."""
        while True:
            f = font(size, bold)
            a, b, r, bot = f.getbbox(s)
            width = r-a+track*(len(s)-1)
            if width <= limit:
                break
            size -= 1
        x = round(x-{'l': 0, 'c': .5, 'r': 1}[align]*width)
        box = (x, round(y), x+width, round(y)+bot-b)
        assert 75 <= x and box[2] <= 1005 and 80 <= y and box[3] <= 1840, (s, box)
        for (l, t, rt, bottom), other in self.boxes:
            assert x >= rt or box[2] <= l or y >= bottom or box[3] <= t, (s, other, box)
        self.boxes.append((box, s))
        if self.opacity < .001:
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

    def footer(self, main, sub, number):
        self.d.line((95, 1678, 985, 1678), RULE, 2)
        self.label(97, 1710, main, 31, ICE, limit=738)
        self.label(97, 1760, sub, 26, PALE, bold=False, limit=770)
        self.label(982, 1711, f'0{number} / 04', 28, DIM, 'r')

    def chrome(self, t):
        d = self.d
        for x, dx in [(77, 1), (1003, -1)]:
            for y, dy in [(82 if dx == 1 else 121, 1), (1837, -1)]:
                d.line((x+dx*17, y, x, y, x, y+dy*17), '#477B9B', 2)
        d.line([(99+5*i, 102+h) for i, h in enumerate((0,0,-4,7,-14,13,-8,3,0,0))], BLUE, 3)
        self.label(162, 86, 'KĪLAUEA   /   EPISODE 59', 26, ICE, track=3)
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
        pts = np.stack(((x-80)*2, (y-820)*2), axis=-1).round().astype(int).tolist()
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


def scene_one(f, t, data):
    revised = t >= 4
    rise = ease((t-4)/.52)
    height = RISE*(CLAIM+(REVISION-CLAIM)*rise)/REVISION
    f.header('Lava fountain height')
    layer = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(layer)
    # Survey reticle below the floating relief.
    for r in (396, 415, 423):
        d.ellipse((540-r, 1225-r*.554, 540+r, 1225+r*.554), outline='#134365', width=2)
    for i in range(144):
        a = i*math.pi/72
        q = 443 if i%6 == 0 else 430
        d.line((540+423*math.cos(a), 1225+235*math.sin(a),
                540+q*math.cos(a), 1225+q*.554*math.sin(a)), '#256389', 2)
    for u in (114, 966):
        sign = 1 if u == 114 else -1
        d.line((u, 510, u, 1020), '#143D62', 1)
        for j in range(34):
            k = 22 if j%5 == 0 else 10
            d.line((u, 510+j*15, u+k*sign, 510+j*15), '#2E6388', 2)
    model = terrain(t)
    layer.paste(model, (80, 820), model.convert('L').point(lambda v: min(255, v*32)))
    f.light(layer, 6, .58)
    lava = fountain(t, height)
    rect = (280, 440, 800, 1210)
    f.im.paste(ImageChops.add(f.im.crop(rect), lava), rect)
    d = f.d
    old = round(YVENT-RISE*CLAIM/REVISION)
    for a, b in [(114, 398), (682, 966)]:
        dashed(d, a, old, b, DIM if revised else ICE, step=22, width=3)
    # Keep the claim below its rule as the revised height sweeps upward.
    f.label(151, old+19, f'{CLAIM} FT', 29, DIM if revised else ICE)
    if revised:
        line_y = round(YVENT-height)
        d.line((114, line_y, 966, line_y), GOLD, 3)
        for x in (114, 966):
            circle(d, x, line_y, 6, '#FFCC66')
        if rise == 1:
            f.label(150, line_y-43, f'{REVISION} FT', 29, '#FFCB6D')
        f.label(99, 270, f'{REVISION} FT', 104, WHITE, limit=406)
        f.label(614, 306, f'({METRES} m)', 43, PALE, 'c', limit=196)
        badge = Image.new('RGB', (290, 160))
        bd = ImageDraw.Draw(badge)
        bd.rounded_rectangle((33, 26, 257, 133), 18, '#341E03', GOLD, 4)
        f.im.paste(ImageChops.add(f.im.crop((706,232,996,392)), bloom(badge, badge, 14, .85)), (706, 232))
        f.label(851, 289, f'+{REVISION/CLAIM-1:.0%}', 61, '#FFCB56', 'c')
        f.label(540, 399, 'USGS DEC 29 REVISION', 33, GOLD, 'c', track=4)
    else:
        f.label(99, 270, f'{CLAIM} FT', 117, WHITE, limit=491)
        f.label(980, 303, 'CLAIMED', 62, ICE, 'r', limit=375)
        f.label(540, 401, 'DEC 28   /   PRELIMINARY REPORT', 30, PALE, 'c', track=3)
    d.line((97, 1510, 983, 1510), RULE, 2)
    d.line((539, 1540, 539, 1630), RULE, 2)
    # Stopwatch and plume line icons.
    circle(d, 156, 1588, 31, edge=BLUE, width=4)
    d.line((156, 1588, 172, 1570), ICE, 4)
    d.line((145,1547,167,1547), BLUE, 5)
    d.line((156,1547,156,1557), BLUE, 4)
    for j in range(3):
        d.arc((593+j*17, 1550, 624+j*17, 1587), 50, 257, ICE, 3)
        d.arc((583+j*17, 1581, 614+j*17, 1619), 258, 445, BLUE, 3)
    f.label(218, 1542, '2h', 55)
    f.label(218, 1606, 'DURATION', 25, PALE, track=3)
    f.label(692, 1542, '23,000 FT', 51, limit=290)
    f.label(692, 1606, 'PLUME', 25, PALE, track=3)
    f.footer('Halemaʻumaʻu   /   USGS HVO', data.onset.strftime('%d %b %Y    ·    %H:%M HST').upper()+
             '    ·    Schematic', 1)


def plot(f, layer, values, area, domain, maximum, color, until, width=4, bars=False):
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
    if bars:
        for u,v in pts:
            d.line((u, bottom, u, v), mix(BLACK, color, .54), 5)
            d.line((u-2, v, u+2, v), ICE, 4)
    else:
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
    elapsed = t-CUTS[1]
    f.header('Sensor comparison')
    co = data.cohort
    d = f.d
    for center, count, label in [(286, co['n_episodes'], 'ERUPTIONS'),
                                  (786, co['n_controls'], 'QUIET DAYS')]:
        f.label(center, 280, str(count), 118, WHITE, 'c')
        f.label(center, 398, label, 31, ICE, 'c', track=3)
    circle(d, 540, 351, 42, '#081C31', RULE, 2)
    f.label(540, 338, 'vs', 36, PALE, 'c')
    d.line((98, 466, 982, 466), RULE, 2)
    f.label(98, 504, 'AUROC', 31, WHITE, track=2)
    f.label(540, 506, '0.5  /  CHANCE', 24, PALE, 'c')
    f.label(982, 504, f'({data.onset.year})', 29, ICE, 'r')
    light = Image.new('RGB', (W,H))
    ld = ImageDraw.Draw(light)
    for i, (name, m) in enumerate(zip(('Naive Seismic Loudness','Infrasound','2-Sensor Fusion'), data.metrics)):
        y = 582+i*183
        c = RED if i<2 else MINT
        f.label(98, y, name, 39, limit=526)
        value = Decimal(str(m['auroc'])).quantize(Decimal('.001'), rounding=ROUND_HALF_UP)
        f.label(800, y-6, str(value), 47, WHITE, 'r')
        d.rounded_rectangle((831,y-8,980,y+42), 8, mix(NAVY,c,.14), mix(NAVY,c,.62), 2)
        f.label(906, y+6, 'FAILS' if i<2 else 'PASS', 28, c, 'c')
        y += 78
        d.rectangle((99,y,981,y+29), '#102A46')
        tip = 99+882*m['auroc']*ease((elapsed-.52*i)/1.14)
        if tip>100:
            ld.rectangle((99,y,tip,y+29), mix(BLACK,c,.56))
            ld.line((99,y,tip,y), c, 3)
            ld.line((tip,y-4,tip,y+33), WHITE, 4)
        d.line((540,y-13,540,y+43), WHITE, 2)
    d.line((98, 1114, 982, 1114), RULE, 2)
    f.label(98, 1159, 'Seismic loudness', 42)
    f.label(982, 1170, '1–5 Hz  /  µm/s', 28, PALE, 'r', False)
    # Two pre-onset records share one amplitude range and a common sweep.
    sweep = -720+715*min(1, max(0,(elapsed+.2)/5.35))
    for i, (record, name, c) in enumerate(zip(data.loud, ('EP59','CTRL59'), (BLUE,VIOLET))):
        y = 1256+169*i
        f.label(98, y+52, name, 28, c, limit=127)
        for j in range(5):
            x = 254+180*j
            d.line((x,y,x,y+138), RULE, 1)
        d.line((254,y+138,974,y+138), RULE, 2)
        plot(f, light, record, (254,y,974,y+138), (-720,0), 1., c, sweep)
    f.label(254, 1603, '−12h', 26, PALE)
    f.label(614, 1603, '−6h', 26, PALE, 'c')
    f.label(974, 1603, 'T = 0', 26, PALE, 'r')
    f.light(light, 8, .58)
    f.footer('HV.RIMD   /   HV.AHUD   /   GOES-18', 'Leave-one-pair-out validation   ·   40 windows', 2)


def clock_label(minutes):
    h, m = divmod(abs(round(minutes)), 60)
    return ('−' if minutes < 0 else '+')+f'{h}h {m:02d}m'


def scene_three(f, t, data):
    elapsed = t-CUTS[2]
    f.header('Episode 59 telemetry')
    # Move quickly through the long pre-scan interval, then dwell on the peaks.
    now = np.interp(elapsed, [0, 1.65, 2., 3.1, 4.2, 5.6], [-720,-180,-165,0,115,180])
    left, right = 186, 958

    def tx(minute):
        return left+(right-left)*(minute+720)/900

    alert, eruption = tx(-data.lead), tx(0)
    f.label(98, 272, data.onset.strftime('%d %b %Y').upper(), 24, PALE, track=2)
    f.label(alert, 269, clock_label(-data.lead)+' ALERT', 29, MINT, 'r', limit=330)
    f.label(982, 269, 'T=0 ERUPTION', 29, GOLD, 'r', limit=282)
    d = f.d
    d.line((alert, 306, alert, 319), MINT, 4)
    d.line((eruption, 306, eruption, 319), GOLD, 4)
    light = Image.new('RGB', (W,H))
    ld = ImageDraw.Draw(light)
    specs = [
        ('HV.RIMD', 'Seismic HF/LF ratio', data.hf, 1.2, BLUE),
        ('GOES-18', 'Orbital heat  /  GW', data.heat, 18, GOLD),
        ('NOAA NEXRAD PHWA', 'Doppler radar  /  dBZ', data.dbz, 80, VIOLET)
    ]
    for i, (src, label, values, ceiling, c) in enumerate(specs):
        y = 349+i*417
        top, bottom = y+77, y+337
        f.label(98,y,src,32,c,limit=394)
        f.label(982,y,label,34,WHITE,'r',limit=475)
        for j in range(6):
            x = tx(-720+j*180)
            d.line((x,top,x,bottom), RULE, 1)
        for j in range(5):
            v = top+65*j
            d.line((left,v,right,v), RULE, 2 if j==4 else 1)
            if j%2 == 0:
                f.label(158,v-10,f'{ceiling*(1-j/4):g}',26,PALE,'r',False)
        for m, col in [(-data.lead,MINT),(0,GOLD)]:
            u = tx(m)
            if now >= m:
                ld.line((u,top-9,u,bottom+9),col,3)
                ld.polygon([(u-7,top-9),(u+7,top-9),(u,top+3)],col)
            else:
                dashed(d,u,top-5,bottom+5,mix(NAVY,col,.7),True)
        plot(f, light, values, (left,top,right,bottom), (-720,180), ceiling,
             c, now, width=5, bars=i==2)
        if now<180 and tx(now)>620:
            d.line((tx(now),top,tx(now),bottom), '#5C86A5', 2)
        if i == 0:
            f.label(214, top+33, '30 min rolling median', 26, PALE, bold=False)
        elif i == 1:
            for j, m in enumerate((values.index[0], values.loc[:-1].idxmax(), values.idxmax())):
                v = top+27+j*78
                txt = ('−3h', '−20m', 'PEAK')[j]
                col = ('#F8A52A', '#FFCA67', '#FFF2B0')[j]
                f.label(235, v+5, txt, 27, PALE)
                if now>=m:
                    f.label(598, v, f'{values.loc[m]:.2f} GW', 35, col, 'r')
                    dot = bottom-260*values.loc[m]/ceiling
                    circle(ld,tx(m),dot,9,col)
                    circle(ld,tx(m),dot,4,BLACK)
                else:
                    f.label(595,v+4,'—',32,DIM,'r')
        else:
            if now >= values.idxmax():
                f.label(220,top+24,f'{values.max():.1f} dBZ',54,VIOLET)
                f.label(223,top+98,'PEAK COLUMN',24,PALE,track=2)
                circle(ld,tx(values.idxmax()),bottom-260*values.max()/ceiling,7,WHITE)
            if now >= data.top.idxmax():
                f.label(220,top+176,f'{data.top.max():,.0f} ft',34,ICE)
                f.label(223,top+222,'RADAR ECHO TOP',22,PALE,track=2)
            elif now < values.idxmax():
                f.label(222,top+58,'Radar confirmation',29,PALE)
                f.label(222,top+116,'First scan at −74 min',26,DIM,bold=False)
        if i<2:
            d.line((98,bottom+44,982,bottom+44),RULE,2)
    for j, s in enumerate(('−12h','−9h','−6h','−3h','0','+3h')):
        f.label(tx(-720+j*180), 1560, s, 26, PALE, 'c')
    f.light(light, 8, .96)
    f.footer('Replay    /    T '+clock_label(now), 'Alert from seismic ratio + heat   ·   Radar shown separately', 3)


def scene_four(f, t, data):
    f.header('Two-sensor fusion')
    d = f.d
    secs = t-CUTS[3]
    light = Image.new('RGB',(W,H))
    ld = ImageDraw.Draw(light)
    scores = data.fusion
    f.label(540, 278, '2026   /   RETROSPECTIVE TEST', 28, PALE, 'c', track=3)
    d.line((540,360,540,601), RULE, 2)
    for i, (name, count, total) in enumerate([
        ('DETECTED',scores['online_replay_tp'],data.cohort['n_episodes']),
        ('FALSE ALARMS',scores['online_replay_fp'],data.cohort['n_controls'])]):
        center = 305+470*i
        f.label(center, 361, f'{count} / {total}', 95, MINT, 'c', limit=419)
        f.label(center, 481, name, 37, WHITE, 'c', track=2)
        for k in range(total):
            x = center+(k-(total-1)/2)*20
            color = mix(BLACK,MINT,.6) if i==0 else '#24675F'
            d.rounded_rectangle((x-6,562,x+6,598),3,'#0A202F',color,2)
            if secs >= .18+.048*k+i*.32:
                if i==0:
                    ld.rectangle((x-5,563,x+5,597),'#188956')
                else:
                    ld.line((x-5,580,x+5,580), MINT, 4)
    d.line((98,655,982,655), RULE, 2)
    # Minute divisions and sweeping hand show the median lead on a 12h dial.
    cx, cy = 258, 869
    a = ease((secs-.36)/1.7)*scores['median_lead_min']/2
    circle(d,cx,cy,151,'#08172A',RULE,2)
    for k in range(60):
        ang = math.radians(k*6-90)
        u,v = math.cos(ang),math.sin(ang)
        r = 104 if k%5==0 else 117
        d.line((cx+r*u,cy+r*v,cx+128*u,cy+128*v), ICE if k%5==0 else '#396282', 4 if k%5==0 else 2)
    if a>0:
        ld.arc((cx-149,cy-149,cx+149,cy+149),-90,a-90,BLUE,8)
    for ang,r,thick in [(a,79,9),(12*a,98,4)]:
        u,v = math.sin(math.radians(ang)), -math.cos(math.radians(ang))
        ld.line((cx,cy,cx+r*u,cy+r*v),BLUE,thick)
    circle(ld,cx,cy,10,WHITE)
    f.label(461,774,f"{scores['median_lead_min']/60:.1f} HR",110,ICE,limit=522)
    f.label(465,919,'MEDIAN WARNING',41,WHITE,limit=514)
    d.rounded_rectangle((98,1076,982,1189),14,'#09203A','#1B5679',2)
    f.label(134,1119,'EPISODE 59',35,PALE)
    f.label(947,1111,clock_label(data.lead)[1:]+' EARLY',47,WHITE,'r',limit=480)
    et = data.etna
    lead = et['lead_min_before_0805_fountaining']
    f.label(98,1262,'MOUNT ETNA (INGV)',35,GOLD)
    f.label(982,1257,f'{lead/60:.1f} HR EARLY',44,WHITE,'r')
    f.label(98,1330,f"{et['pre_max_persist_ratio']:.1f}x TREMOR RAMP",29,PALE)
    f.label(982,1330,'BEFORE FOUNTAINING',27,PALE,'r')
    if data.ramp is not None:
        ramp = data.ramp
        trigger = ramp[ramp>3].index[0]
        x0, x1, top, bottom = 103, 973, 1412, 1590
        for j in range(4):
            y = top+(bottom-top)*j/3
            d.line((x0,y,x1,y),RULE,2)
        for minute, s, col in [(trigger, et['trigger_utc']+'  ALERT', MINT),
                               (trigger+lead, '08:05 UTC  FOUNTAIN', GOLD)]:
            u = x0+(minute+720)/715*(x1-x0)
            dashed(d,u,top-8,bottom+6,col,True,step=15,width=3)
            f.label(u if minute==trigger else 980,1619,s,23,col,'c' if minute==trigger else 'r')
        now = -720+715*ease((secs-1.25)/2.)
        plot(f,light,ramp,(x0,top,x1,bottom),(-720,-5),25,GOLD,now,5)
        if now>=ramp.idxmax():
            u = x0+(ramp.idxmax()+720)/715*(x1-x0)
            v = bottom-ramp.max()*(bottom-top)/25
            circle(ld,u,v,7,WHITE)
            circle(ld,u,v,11+6*math.sin(secs*4)**2,edge=GOLD,width=2)
    f.light(light,9,.82)
    f.footer('Kīlauea   /   HV.RIMD + GOES-18', 'Etna   ·   Single case   ·   02 Jun 2025   ·   IV.ECPN', 4)


SCENES = (scene_one, scene_two, scene_three, scene_four)


def frame_at(index, data):
    t = index/FPS
    i = sum(t>=c for c in CUTS[1:-1])
    for j, cut in enumerate(CUTS[1:-1]):
        if abs(t-cut)<FADE/2:
            # Center each dissolve on the narration beat. Stagger the type
            # opacity so different titles never occupy the same pixels.
            u = (t-cut)/FADE+.5
            a, b = Frame(ease(1-2*u)), Frame(ease(2*u-1))
            SCENES[j](a, t, data)
            SCENES[j+1](b, t, data)
            f = Frame()
            # Protect the visible type from the other scene's moving graphics.
            mask = Image.new('L', (W,H), round(255*ease(u)))
            md = ImageDraw.Draw(mask)
            active = a if u < .5 else b
            shade = ease(active.opacity/.32)
            protect = round(255*((1-shade)*ease(u) + shade*(u >= .5)))
            for (l, top, r, bottom), _ in active.boxes:
                pad = 16
                md.rectangle((l-pad,top-pad,r+pad,bottom+pad),protect)
            mask = mask.reduce(4).filter(ImageFilter.GaussianBlur(1.6)).resize((W,H))
            f.im = Image.composite(b.im,a.im,mask)
            f.d = ImageDraw.Draw(f.im)
            break
    else:
        f = Frame()
        SCENES[i](f, t, data)
    f.chrome(t)
    # Confine the bloom kernels too.
    for box in ((0,0,75,H),(1006,0,W,H),(75,0,1006,80),(75,1841,1006,H)):
        f.im.paste(rgb(NAVY),box)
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


def verify():
    info = json.loads(subprocess.check_output([
        'ffprobe','-v','error','-show_streams','-of','json',str(MOVIE)]))
    v, a = info['streams']
    assert (v['width'],v['height'],v['codec_name'],v['pix_fmt']) == (W,H,'h264','yuv420p')
    assert int(v['nb_frames'])==N and v['avg_frame_rate']==f'{FPS}/1'
    assert a['codec_type']=='audio' and abs(float(a['duration'])-29.38)<.025
    assert abs(float(v['duration'])-N/FPS)<.001
    print(f"{MOVIE.name}   {W}×{H}   {v['duration']} s   {a['codec_name']} {a['duration']} s")
    out = HERE / 'keyframes'
    out.mkdir(exist_ok=True)
    for t in STILLS:
        subprocess.run(['ffmpeg','-v','error','-y','-ss',f'{t:.1f}','-i',str(MOVIE),
                        '-frames:v','1','-update','1',str(out / f'kilauea_{t:04.1f}s.png')],check=True)


if __name__=='__main__':
    render()
    verify()
