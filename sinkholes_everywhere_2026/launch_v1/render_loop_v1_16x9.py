#!/usr/bin/env python3
"""Silent 16:9 field atlas. From the repository root run
blue_holes_2026/.venv/bin/python sinkholes_everywhere_1227/launch_v1/render_loop_v1_16x9.py
Requires adjacent survey archives, macOS Avenir Next and Menlo, clang++, ffmpeg
and ffprobe. --preview renders a sample sheet in /tmp. --verify re-extracts QC.
The data transformations and C++ rasterizer are from render_cinema_v1_9x16.py.
"""
import ctypes as ct
import json
import math
import os
import subprocess as sp
import sys
import tempfile
import time
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / 'results'
SKY = HERE.parent / 'raw_sources/space'
BLUE = HERE.parents[1] / 'blue_holes_2026'
MOVIE = HERE / 'sinkholes_everywhere_loop_v1_16x9.mp4'
SHEET = HERE / 'contact_sheet_loop_16x9.png'
os.environ.setdefault('MPLCONFIGDIR', str(Path(tempfile.gettempdir()) / 'millhopper_mpl'))
import numpy as np
import rasterio
from rasterio.windows import Window
from pyproj import Transformer
from scipy.ndimage import gaussian_filter
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageColor
from matplotlib.colors import LinearSegmentedColormap

W,H,FPS = 1920,1080,30
B='#0B1120'
WHITE='#FFFFFF'
INK='#0F172A'
LIGHT='#F6F9FF'
MUTED='#B5C5DA'
RULE='#34435B'
PANEL='#131F33'
MINT,CYAN,PEACH,LILAC = COLORS = ('#A2EDAE','#55EAF4','#FFAF65','#C2ADFF')
NAMES=['LAND','OCEAN','AIR','SPACE']

BEAT, HALF, COUNT = 4, .14, 480
L, END, X, R = 64, 1200, 1280, 1856
QC = (2,6,10,14)
BADGES = ('USGS 3DEP  ·  1 m LiDAR', 'NOAA  ·  BlueTopo',
          'FAA  ·  3.67M PIREPs', 'ESA Gaia DR3  +  BOSS DR12')
RES=Image.Resampling.LANCZOS
rgb = ImageColor.getrgb

def ease(t,a=0.,b=1.):
    u=max(0,min(1,(t-a)/(b-a)))
    return u*u*(3-2*u)

def mix(a,b,u):
    return tuple(round(x+(y-x)*u) for x,y in zip(rgb(a),rgb(b)))

def read(name):
    return json.loads((DATA/(name+'.json')).read_text())

def rows(filename):
    with (SKY/filename).open() as f:
        for line in f:
            if line.strip() and not line.startswith('#'):
                yield [s.strip() for s in line.split('\t')]

def load():
    global land,ky,dem,spill,bathy,c1,wave,pr,tot,rate,lat,lon,air,hot,avg,cloud,stars,diam,deficit
    j=read('land_realm_wave2_results')
    land=j['verified_classic_natural_anchors'][0]
    ky=sorted([p['d4_escape_depth_ft'] for p in j['all_leads_audited']
               if p['tile']=='Mammoth_Cave_KY_1m' and p['classification'].startswith('RURAL')])
    with np.load(DATA/'millhopper_1m_cutout_v2.npz') as d:
        dem=d['z']
        spill=float(d['escape_elev_m'])
    assert len(ky)==6 and round((spill-dem.min())/.3048,1)==land['tile_scale_d4_escape_relief_ft']
    j=read('ocean_realm_wave2_results')
    c1=j['published_wave1_summary']['pourtales_C1']
    wave=j['wave2_expansion']
    pr=wave['rim_safe_survivors'][0]['d4_drop_ft']
    with rasterio.open(BLUE/'data/tiles/BF2HB2K7.tiff') as src:
        x,y=Transformer.from_crs(4326,src.crs,always_xy=True).transform(-80.4198,24.7739)
        i,k=src.index(x,y)
        n=round(600/src.res[0])
        bathy=src.read(1,window=Window(k-n,i-n,2*n,2*n),masked=True).filled(np.nan)
        assert np.isfinite(bathy).all() and abs(bathy.min()-c1['floor_depth_m'])<.01
    air=read('air_realm_wave2_normalized')
    avg=1000*air['conus_dedup_sev_extrm']/air['conus_valid_pireps']
    with np.load(DATA/'air_conus_normalized_grid_v3.npz') as d:
        lat,lon,tot=d['lat_edges'],d['lon_edges'],d['grid_total']
        rate=np.divide(1000.*d['grid_sev'],tot,where=tot>=1000,out=np.full(tot.shape,np.nan))
    i,k=np.unravel_index(np.nanargmax(rate),rate.shape)
    assert (lat[i]+.5,lon[k]+.5)==(33.5,-116.5)
    hot=rate[i,k]
    cloud=read('space_realm_wave2_results')['dark_nebulae_gaia_dr3'][0]
    ra,dec=cloud['refined_core_center_deg']
    gaia=np.array([(float(v[1]),float(v[2]),float(v[3]),float(v[4] or 1.7))
                   for v in rows('barnard68_gaia_dr3_vizier.tsv') if v[0].isdigit() and v[3]])
    # North up, east left. Include only sources with measured G.
    dx=(ra-gaia[:,0])*60*math.cos(math.radians(dec))
    dy=(dec-gaia[:,1])*60
    stars=np.stack([dx,dy,gaia[:,2],gaia[:,3]])[:,(abs(dx)<=7)&(abs(dy)<=7)]
    assert (np.hypot(dx,dy)<=1).sum()==cloud['refined_core_r1_0_stars']
    boss=next(v for v in rows('mao2017_boss_dr12_voids.tsv') if v[:2]==['CMASS South','6142'])
    diam=2*float(boss[7])*3.261563777/.6736
    deficit=-100*float(boss[9])
    # Cross-check the plotted populations and the catalog selection.
    assert np.isfinite(rate).sum()==air['cells_ge_1000_pireps_count']
    global_count = f"{air['total_valid_pireps_global']/1e6:.2f}M"
    assert global_count in BADGES[2]
    assert round(hot,3)==air['top15_cells_by_rate_min1000'][0]['sev_per_1000_pireps']
    assert air['artcc_ranked_by_raw_count'][0]['artcc']=='ZDV'
    ranked=air['artcc_ranked_by_sev_per_1000_pireps']
    assert (ranked[0]['artcc'],ranked[6]['artcc'])==('ZLA','ZDV')
    assert len(gaia)==cloud['sources_with_g_photometry']
    entry=read('space_realm_wave2_results')['boss_dr12_zobov_mao2017']['top5_deepest_clean_interior'][0]
    assert (entry['id'],entry['diameter_mly_p18'],entry['min_density_deficit_pct'])==(6142,round(diam,1),deficit)
    print(f'Loaded {dem.shape} DEM, {bathy.shape} soundings, {np.isfinite(rate).sum()} cells, '
          f'{stars.shape[1]} Gaia stars, BOSS diameter {diam:.2f} Mly',flush=True)

# A small CPU triangle shader avoids per-frame Matplotlib polygon sorting.
# The camera is orthographic. Interpolate the actual DEM height, grid indices
# and diffuse lighting at each sample, with hidden surfaces removed by depth.
SHADER=r"""
#include <algorithm>
#include <cmath>
#include <vector>
using namespace std;
struct V {float x,y,d,u,v,z,lit;};
float dist(float a,float period) {return abs(a-period*roundf(a/period));}
extern "C" void render(unsigned char *out, int W,int H,V *verts,int nx,int ny,
                        float *pal,int sea,int side) {
    vector<float> depth(W*H,-1e9f);
    auto tri=[&](const V &a,const V &b,const V &c) {
        float bx=b.x-a.x,by=b.y-a.y,cx=c.x-a.x,cy=c.y-a.y;
        float det=bx*cy-by*cx;
        if(abs(det)<1e-6f) return;
        int x0=max(0,int(ceilf(min({a.x,b.x,c.x}))));
        int x1=min(W-1,int(floorf(max({a.x,b.x,c.x}))));
        int y0=max(0,int(ceilf(min({a.y,b.y,c.y}))));
        int y1=min(H-1,int(floorf(max({a.y,b.y,c.y}))));
        float px=cy/det,py=-cx/det,qx=-by/det,qy=bx/det;
        auto slope=[&](float u,float v) {
            float dx=u*px+v*qx,dy=u*py+v*qy;
            return sqrtf(dx*dx+dy*dy)+1e-6f;
        };
        float dz=slope(b.z-a.z,c.z-a.z);
        float du=slope(b.u-a.u,c.u-a.u),dv=slope(b.v-a.v,c.v-a.v);
        for(int y=y0;y<=y1;y++) for(int x=x0;x<=x1;x++) {
            float p=(x-a.x)*px+(y-a.y)*py,q=(x-a.x)*qx+(y-a.y)*qy;
            if(p<-.0001f||q<-.0001f||p+q>1.0001f) continue;
            float l=1-p-q;
            int i=y*W+x;
            float d=l*a.d+p*b.d+q*c.d;
            if(d<depth[i]) continue;
            depth[i]=d;
            float z=l*a.z+p*b.z+q*c.z, u=l*a.u+p*b.u+q*c.u,v=l*a.v+p*b.v+q*c.v;
            float light=l*a.lit+p*b.lit+q*c.lit;
            float *col=pal+3*clamp(int((sea?(z+264)/77:(z-15)/40)*1023),0,1023);
            float r,g,bv;
            if (sea) {
                float mesh=min(dist(u,3)/du,dist(v,3)/dv);
                float grid=clamp(1.50f-mesh,0.f,1.f);
                float iso=clamp(1.9f-dist(z,5)/dz,0.f,1.f)*min(1.f,dz*60);
                float edge=min(min(u,nx-1-u)/du,min(v,ny-1-v)/dv);
                float wire=max(max(grid,.95f*iso),clamp(2.8f-edge,0.f,1.f));
                float illum=.31f*light+wire*.77f;
                r=col[0]*illum+iso*49;g=col[1]*illum+iso*45;bv=col[2]*illum+iso*35;
            } else if (side && v>=side-1-.0001f) {
                float stripe=clamp(1.6f-dist(z,5)/dz,0.f,1.f);
                float f=(z-8)/47;
                float lip=clamp(4.f-(v-side+1)/dv,0.f,1.f);
                float layer=f*.75f+stripe*.25f;
                r=15+layer*33+lip*200;g=31+layer*84+lip*172;bv=40+layer*67+lip*109;
            } else {
                float iso=clamp(1.7f-dist(z,2)/dz,0.f,1.f)*min(1.f,dz*60);
                float grid=clamp(1.1f-min(dist(u,25)/du,dist(v,25)/dv),0.f,1.f);
                float f=light*(1-.35f*iso-.16f*grid);
                r=col[0]*f;g=col[1]*f;bv=col[2]*f;
            }
            out[3*i]=clamp(r,0.f,255.f);out[3*i+1]=clamp(g,0.f,255.f);
            out[3*i+2]=clamp(bv,0.f,255.f);
        }
    };
    for(int i=0;i<ny-1;i++)for(int j=0;j<nx-1;j++){
        V *p=verts+i*nx+j;
        tri(*p,p[1],p[nx]);tri(p[1],p[nx+1],p[nx]);
    }
}
"""
def compile_shader(tmp):
    path=Path(tmp)/'terrain.dylib'
    sp.run(['clang++','-x','c++','-std=c++17','-O3','-dynamiclib','-o',str(path),'-'],
           input=SHADER.encode(),check=True)
    global raster
    raster=ct.CDLL(str(path)).render
    raster.argtypes=[ct.c_void_p,ct.c_int,ct.c_int,ct.c_void_p,ct.c_int,ct.c_int,ct.c_void_p,ct.c_int,ct.c_int]
    raster.restype=None

@lru_cache(None)
def palette(sea):
    stops=['#58FCFF','#1EDFD3','#149FBE','#137FC0','#55EAF4'] if sea else [
        '#10464F','#247969','#4BA578','#90CA86','#D5DA91','#FCE19E']
    return np.ascontiguousarray(255*LinearSegmentedColormap.from_list('relief',stops,N=1024)(
        np.linspace(0,1,1024))[:,:3],np.float32)

def relief(sea,t):
    w,h=END-L, (664 if sea else 526)
    if sea:
        z=bathy
        angle=math.radians(8+49*t)
        elev=math.radians(36+6*t)
        scale_z=4/8
        side=0
        profile=None
    else:
        # Gradually peel away the southern half to the exact floor row.
        cut=66*(1-ease(t,.015,.50))
        iy=250+int(cut)
        f=cut-int(cut)
        profile=dem[iy,125:376]*(1-f)+dem[iy+1,125:376]*f
        z=np.vstack([dem[119:iy,125:376],profile,np.full(251,8.)])
        angle=math.radians(-22+39*t)
        elev=math.radians(32+7*t)
        scale_z=1.34
        side=len(z)-1
    ny,nx=z.shape
    v,u=np.indices(z.shape)
    py=v.astype(float)
    if not sea:
        py[-2:]=iy-119+f
    x=u-(nx-1)/2
    y=py-py.max()/2
    alt=(z-z.min())*scale_z
    xx=x*np.cos(angle)-y*np.sin(angle)
    a=x*np.sin(angle)+y*np.cos(angle)
    yy=np.sin(elev)*a-np.cos(elev)*alt
    dep=np.cos(elev)*a+np.sin(elev)*alt
    # Stable normalization of the projected footprint, allowing extra headroom for bloom.
    s=min((w-32)/np.ptp(xx),(h-24)/np.ptp(yy))
    xx=(xx-(xx.max()+xx.min())/2)*s+w/2
    yy=(yy-(yy.max()+yy.min())/2)*s+h/2
    gy,gx=np.gradient(gaussian_filter(z if sea else z[:-1],.8)*scale_z)
    light=(.96+.54*gx+.48*gy)/np.sqrt(1+gx*gx+gy*gy)
    light=np.clip(light,.35,1.22)
    if not sea: light=np.vstack((light,light[-1]))
    verts=np.ascontiguousarray(np.stack([2*xx,2*yy,dep,u,v,z,light],axis=-1),np.float32)
    buf=np.empty((h*2,w*2,3),np.uint8)
    buf[:]=rgb(B)
    pal=palette(sea)
    raster(buf.ctypes.data,w*2,h*2,verts.ctypes.data,nx,ny,pal.ctypes.data,sea,side)
    im=Image.fromarray(buf).resize((w,h),RES)
    if sea:
        small=im.resize((w//4,h//4),Image.Resampling.BILINEAR)
        glow=ImageChops.subtract(small,Image.new('RGB',small.size,B)).filter(ImageFilter.GaussianBlur(3))
        im=ImageChops.add(im,glow.resize(im.size).point(lambda c:c*.44))
    return im,profile,xx[-2],yy[-2]

@lru_cache(None)
def face(style,size):
    if style=='mono':
        return ImageFont.truetype('/System/Library/Fonts/Menlo.ttc', size)
    index={'bold':0,'demi':2,'medium':5,'heavy':8}[style]
    return ImageFont.truetype('/System/Library/Fonts/Avenir Next.ttc',size,index=index)

@lru_cache(512)
def ink(s,style,size,width):
    assert chr(0x2014) not in s
    while size>=20:
        f=face(style,size)
        l,t,r,b=f.getbbox(s)
        if r-l<=width+1:
            mask=Image.new('L',(r-l+8,b-t+8))
            ImageDraw.Draw(mask).text((4-l,4-t),s,font=f,fill=255)
            return mask.crop(mask.getbbox()),size
        size-=1
    raise ValueError((s,width))

class Page:
    """Measure actual glyph masks. Reserve the plots, rules and captions in
    one coordinate system. Separate ink allows dissolves without double type.
    """
    def __init__(self):
        self.im=Image.new('RGB',(W,H),B)
        self.d=ImageDraw.Draw(self.im)
        self.boxes=[]
        self.type=[]

    def reserve(self,box,name):
        x,y,r,b=box
        assert 48<=x<r<=1872 and 22<=y<b<=1046,(name,box)
        for (l,t,u,v),other in self.boxes:
            assert x>=u or y>=v or r<=l or b<=t,(name,box,other,(l,t,u,v))
        self.boxes.append((box,name))
        return box

    def label(self,s,x,y,size,col=LIGHT,style='bold',width=R-X,align='l',minimum=24,alpha=1):
        mask,sz=ink(s,style,size,width)
        assert sz>=minimum,(s,sz)
        x=round(x-{'l':0,'c':.5,'r':1}[align]*mask.width)
        y=round(y)
        box=self.reserve((x,y,x+mask.width,y+mask.height),s)
        self.type.append((box,col,mask,alpha))
        return box

    def write(self,alpha=1):
        for box,col,mask,f in self.type:
            a=f*alpha
            if a>0:
                self.im.paste(col,box,mask if a==1 else mask.point(lambda x:x*a))
        self.type.clear()

    def plot(self,im,x,y):
        self.reserve((x,y,x+im.width,y+im.height),'plot')
        self.im.paste(im,(x,y))

    def rule(self,x,y,end,h=2,col=RULE):
        self.reserve((x,y,end,y+h),'rule')
        self.d.rectangle((x,y,end-1,y+h-1),col)

    def panel(self,y,b):
        self.d.rounded_rectangle((X,y,R,b),22,PANEL,outline='#25354D',width=2)

    def heading(self,k,name,meta):
        c=COLORS[k]
        self.reserve((L,157,L+33,181),'section icon')
        for i in range(3):
            x=L+10*i
            self.d.polygon([(x,180),(x+6,157),(x+12,157),(x+6,180)],c)
        self.label(name,L+50,156,31,c,'bold',542)
        self.label(meta,END,158,26,MUTED,'demi',534,'r')

    def location(self,k,title,place):
        self.label(title,X,155,64,LIGHT,'bold',R-X,'l',54)
        c=COLORS[k]
        self.reserve((X,228,X+26,260),'locator')
        d=self.d
        d.ellipse((X,228,X+23,251),c)
        d.polygon([(X+2,245),(X+21,245),(X+12,259)],c)
        d.ellipse((X+7,235,X+16,244),B)
        self.label(place,X+40,231,33,MUTED,'demi',R-X-40)
        self.rule(X,288,R)

    def metric(self,y,number,unit,text,c,size=112):
        box=self.label(number,X,y,size,c,'bold',380,'l',94)
        if unit:
            m,_=ink(unit,'demi',size//2,R-box[2]-16)
            self.label(unit,box[2]+16,box[3]-m.height,size//2,c,'demi',R-box[2]-16)
        self.label(text,X,box[3]+16,34,LIGHT,'demi')

def pin(d,x,y,r,col,border=B,w=3):
    d.ellipse((x-r,y-r,x+r,y+r),fill=col,outline=border,width=w)

def land_page(t):
    p=Page()
    p.heading(0,'ELEVATION CUTAWAY','250 m across   ·   1.34× height')
    p.location(0,"Devil's Millhopper",'Alachua, FL')
    depth=land['tile_scale_d4_escape_relief_ft']
    p.metric(322,f'{depth:.0f}','ft','Depth to spill level',MINT)
    p.metric(492,f"{land['pit_max_slope_deg_sigma1_5m']:.1f}",'deg','Steepest wall',MINT)
    p.panel(662,956)
    p.label('Mammoth Cave, KY',X+26,689,34,LIGHT,'bold',388)
    p.label(f'{min(ky):.0f}-{max(ky):.0f} ft',R-26,692,29,MINT,'bold',150,'r')
    p.label('6 rural dolines',X+26,737,27,MUTED,'demi')
    for i,value in enumerate(ky):
        x=X+28+267*(i//3)
        y=792+(i%3)*57
        p.reserve((x,y,x+161,y+16),'bar')
        p.d.rounded_rectangle((x,y,x+160,y+15),6,'#273B50')
        w=160*value/86*ease(t,.025+i*.024,.26+i*.024)
        if w>1:
            p.d.rounded_rectangle((x,y,x+w,y+15),min(w/2,6),mix('#4CBDAA',MINT,i/5))
        p.label(f'{value:.1f}',x+241,y-3,28,LIGHT,'demi',74,'r')
    im,z,x,y=relief(False,t)
    u=ease(t,.03,.96)
    # Trace an identical sub-cell position on the 3D lip and 2D profile.
    j=(len(z)-1)*u
    sx,sy=[np.interp(j,np.arange(len(z)),q) for q in (x,y)]
    pin(ImageDraw.Draw(im),sx,sy,10,WHITE)
    p.plot(im,L,200)
    p.label('CROSS SECTION',L,747,28,MINT)
    p.label('West to east',END,748,26,MUTED,'demi',300,'r')
    x0,x1=L+112,END-12
    for h,txt in [(812,'0 ft'),(872,'55 ft'),(933,f'{depth:.0f} ft')]:
        p.label(txt,x0-25,h-10,25,MUTED,'demi',90,'r')
    p.reserve((x0-11,785,END,959),'profile')
    xs=np.linspace(x0,x1,len(z))
    ys=812+121*(spill-z)/(spill-dem.min())
    assert ys.min()>796 and ys.max()<947
    pts=list(zip(xs,ys))
    d=p.d
    d.polygon(pts+[(x1,956),(x0,956)],'#143038')
    for base in (812,872,933):
        for a in range(x0,x1,15):
            d.line((a,base,a+8,base),'#476177',2)
    d.line(pts,MINT,5,joint='curve')
    px=x0+(x1-x0)*u
    d.line((px,792,px,956),WHITE,2)
    pin(d,px,np.interp(px,xs,ys),10,WHITE)
    return p

def ocean_page(t):
    p=Page()
    p.heading(1,'SEAFLOOR RELIEF','1.2 km across   ·   4× vertical exaggeration')
    p.location(1,'Pourtales C1','Florida Straits')
    p.metric(330,f"{c1['background_relief_ft']:.0f}",'ft','Seafloor drop',CYAN,148)
    p.label(f"{c1['floor_depth_m']:.1f} m floor",X,528,34,MUTED,'demi')
    n=wave['rejected_total_among_eligible']
    total=wave['dedup_eligible_native_ge15m_60_to_1800m']
    for i,(number,title,sub) in enumerate([
        (f'{pr:.0f} ft','West Puerto Rico','3 m lidar pit'),
        (f'{100*n/total:.1f}%','Raw pits rejected',f'Glitch flags  ·  {n}/{total}')]):
        y=600+i*188
        p.panel(y,y+168)
        p.label(number,X+24,y+56,65,CYAN,'bold',209,'l',53)
        p.label(title,X+252,y+47,33,LIGHT,'bold',306)
        p.label(sub,X+252,y+99,28,MUTED,'demi',306)
    p.plot(relief(True,t)[0],L,199)
    p.label('Elevation (m)',L,905,30,LIGHT,'demi',235)
    # Same unlit depth ramp as the shader, sampled at labeled elevations.
    a,b=330,END-33
    z=np.linspace(-260,-190,b-a)
    row=palette(True)[((z+264)/77*1023).astype(int)]
    p.plot(Image.fromarray(row[None].astype('uint8')).resize((b-a,16)),a,893)
    for v in (-260,-245,-230,-215,-200,-190):
        p.label(str(v),a+(b-a)*(v+260)/70,925,25,MUTED,'demi',70,'c')
    return p

# Native one-degree cells, with a separate Natural Earth outline for orientation.
MW,MH=END-L,574
BINS=[0,2,4,6,10,20,40]
HEAT=['#294774','#396C9E','#4CA6B9','#7AD3C1','#F5D477','#FF9451','#FF5148']
def mapxy(x,y):
    return (x-lon[0])/(lon[-1]-lon[0])*MW,(lat[-1]-y)/(lat[-1]-lat[0])*MH

@lru_cache(None)
def map_layer():
    im=Image.new('RGB',(MW*3,MH*3),'#0F1A2D')
    d=ImageDraw.Draw(im)
    outline=HERE.parents[1]/'emit_methane_1215/data/raw/ne/ne_50m_admin_0_countries.geojson'
    coast=[]
    if not outline.exists():
        raise FileNotFoundError(outline)
    else:
        country=next(f for f in json.loads(outline.read_text())['features']
                     if f['properties']['ADMIN']=='United States of America')
        for poly in country['geometry']['coordinates']:
            if not any(-126<=x<=-66 and 24<=y<=50 for x,y in poly[0]): continue
            pts=[tuple(round(z*3) for z in mapxy(x,y)) for x,y in poly[0]]
            coast.append(pts)
            d.polygon(pts,fill='#202F46')
    for j in range(len(lat)-1):
        for i in range(len(lon)-1):
            x,y=mapxy(lon[i],lat[j+1])
            a,b=mapxy(lon[i+1],lat[j])
            if np.isfinite(rate[j,i]):
                c=HEAT[np.searchsorted(BINS,rate[j,i],side='right')-1]
                d.rectangle((round(x*3)+1,round(y*3)+1,round(a*3)-2,round(b*3)-2),c)
            else:
                d.point((round(1.5*(x+a)),round(1.5*(y+b))),fill=RULE)
    for line in coast:
        d.line(line,fill='#D3DEED',width=4,joint='curve')
    assert coast
    return im

@lru_cache(None)
def map_base():
    return map_layer().resize((MW,MH),RES)

def radar(t):
    """Magnifying lens centered on the winning grid cell, at native aspect."""
    x,y=mapxy(-116.5,33.5)
    lock=ease(t,.015,.36)
    r=round(127-56*lock)
    pad=152
    s=3
    m=pad*s
    a=Image.new('RGBA',(2*m,2*m))
    d=ImageDraw.Draw(a)
    phase=t*4%1
    def circle(rad):
        return (m-rad*s,m-rad*s,m+rad*s,m+rad*s)
    d.ellipse(circle(r+24*phase),outline=(*rgb(PEACH),round(240*math.sin(math.pi*phase))),width=7)
    extent=s*r/(1+1.8*lock)
    patch=map_layer().resize((2*r*s,)*2,RES,box=(s*x-extent,s*y-extent,s*x+extent,s*y+extent))
    mask=Image.new('L',patch.size)
    ImageDraw.Draw(mask).ellipse((0,0,mask.width-1,mask.height-1),255)
    a.paste(patch,(m-r*s,m-r*s),mask)
    for radius,c,w in [(r+4,INK,8),(r+2,PEACH,4),(r-2,B,2)]:
        d.ellipse(circle(radius),outline=c,width=w*s)
    for u,v in [(1,0),(0,1),(-1,0),(0,-1)]:
        for color,width in [(INK,8),(WHITE,4)]:
            d.line([(m+u*k*s,m+v*k*s) for k in (r-15,r+14)],color,width*s)
    d.ellipse(circle(7),fill=B,outline=WHITE,width=6)
    a=a.resize((2*pad,)*2,RES)
    im=map_base().copy()
    im.paste(a,(round(x)-pad,round(y)-pad),a)
    return im

def air_page(t):
    p=Page()
    p.heading(2,'SEVERE TURBULENCE','1° × 1° cells   ·   ≥ 1,000 reports per cell')
    p.location(2,'Banning Pass','Near Los Angeles, CA')
    p.metric(322,f'{hot/avg:.1f}x','','US severe share',PEACH)
    p.metric(493,f'{hot:.0f}','/ 1,000','Severe pilot reports',PEACH)
    p.panel(666,956)
    p.label('Airspace rankings',X+30,698,36)
    for i,(name,rank) in enumerate([('Denver',7),('Los Angeles',1)]):
        y=775+i*99
        p.label(name,X+30,y,32,LIGHT,'demi',202)
        color=PEACH if i else MUTED
        p.label(f'#{i+1} raw',X+353,y+1,32,color,'bold',111,'r')
        p.reserve((X+368,y+2,X+404,y+26),'rank arrow')
        p.d.line((X+368,y+14,X+400,y+14),color,3)
        p.d.line([(X+390,y+4),(X+401,y+14),(X+390,y+24)],color,3)
        p.label(f'#{rank} rate',R-30,y+1,32,color,'bold',128,'r')
    p.rule(X+30,836,R-30)
    p.plot(radar(t),L,219)
    p.label('33.5° N   116.5° W',L,817,26,PEACH,'mono',330)
    p.label(f"{air['conus_valid_pireps']/1e6:.2f}M US region   /   {air['total_valid_pireps_global']/1e6:.2f}M worldwide",
            END,817,26,MUTED,'demi',676,'r')
    p.label('Severe reports per 1,000',L,905,30,LIGHT,'demi',383)
    for i,val in enumerate(BINS):
        x=470+i*105
        p.rule(x,892,x+99,18,HEAT[i])
        p.label(str(val)+('+' if i==6 else ''),x+49,925,27,LIGHT,'demi',95,'c')
    return p

@lru_cache(None)
def starfield():
    # Flux-compressed point spread functions. All signal is generated at
    # catalog coordinates, without adding stars or removing core detections.
    n=1764
    dx,dy,g,bp=stars
    a=(dx/14+.5)*(n-1)
    b=(dy/14+.5)*(n-1)
    hue=np.clip((bp-.65)/2.9,0,1)[:,None]
    tint=(1-hue)*[.56,.79,1.]+hue*[1.,.68,.46]
    flux=np.clip(10**(.19*(19.2-g)),.3,55)
    buf=np.zeros((n,n,3),np.float32)
    for i,j in ((0,0),(0,1),(1,0),(1,1)):
        u=a.astype(int)+i
        v=b.astype(int)+j
        w=(1-abs(a-u))*(1-abs(b-v))*flux
        np.add.at(buf,(v.clip(0,n-1),u.clip(0,n-1)),w[:,None]*tint)
    sig=gaussian_filter(buf,(1.22,1.22,0))*23+gaussian_filter(buf,(3.3,3.3,0))*9
    glow=gaussian_filter(buf,(12,12,0))
    sig+=glow*[2.4,3.2,7]
    src=255*(1-np.exp(-sig*.62))
    yy,xx=np.ogrid[-1:1:n*1j,-1:1:n*1j]
    fade=np.clip((1-np.hypot(xx,yy))/.24,0,1)
    final=np.minimum(255,src*fade[:,:,None]+rgb(B))
    return Image.fromarray(final.astype('uint8'))

def sky_disk(size):
    # The aperture and sky scale together, including during the pullback.
    im=starfield().resize((size,size),Image.Resampling.BILINEAR)
    mid=size/2
    r=mid/7
    # The aperture halo follows the current projection scale.
    mask=Image.new('L',im.size)
    ImageDraw.Draw(mask).ellipse((mid-r,mid-r,mid+r,mid+r),outline=190,width=6)
    im.paste(CYAN,(0,0,size,size),mask.filter(ImageFilter.GaussianBlur(7)))
    d=ImageDraw.Draw(im)
    for off,c,w in [(3,'#125269',6),(1,'#22ABBF',4),(0,CYAN,3)]:
        d.ellipse((mid-r-off,mid-r-off,mid+r+off,mid+r+off),outline=c,width=w)
    for dx,dy in [(1,0),(-1,0),(0,-1),(0,1)]:
        d.line([(mid+i*dx,mid+i*dy) for i in (r+6,r+17)],CYAN,width=3)
    return im

@lru_cache(None)
def shell_background():
    y,x=np.ogrid[-390:390,-390:390]
    r=np.hypot(y,x)
    rim=np.exp(-abs(r-320)/29)
    light=rim*.8+(r<320)*(.08+.72*(r/320)**4)
    return Image.fromarray(np.uint8(rgb(B)+light[:,:,None]*[67,47,129]))

def sphere(t):
    # Equivalent-volume diagram based on the Mao catalog radius. Draw far
    # meridians faintly through the near side, including at limb crossings.
    im=shell_background().resize((1560,1560))
    d=ImageDraw.Draw(im)
    phi=np.linspace(0,math.tau,257)
    tilt=.32+.09*math.sin(t*3)
    for front in (False,True):
        def curve(x,y,z):
            dep=z*math.cos(tilt)-y*math.sin(tilt)
            yy=y*math.cos(tilt)+z*math.sin(tilt)
            pts=np.column_stack((780+640*x,780+640*yy))
            select=(dep>=0)==front
            for seg in np.split(pts,np.flatnonzero(np.diff(select))+1):
                if len(seg)>1 and select[0]:
                    d.line(list(map(tuple,seg)),fill='#9D86EF' if front else '#473970',
                           width=4 if front else 3,joint='curve')
                select=select[len(seg):]
        for a in np.arange(12)*math.pi/12+1.42*t:
            curve(np.cos(phi)*math.cos(a),np.sin(phi),np.cos(phi)*math.sin(a))
        for a in np.deg2rad(np.arange(-75,76,15)):
            curve(math.cos(a)*np.cos(phi),np.full_like(phi,math.sin(a)),math.cos(a)*np.sin(phi))
    d.ellipse((140,140,1420,1420),outline='#E2D9FF',width=7)
    return im.resize((780,780),RES)

def space_page(t):
    p=Page()
    sec=t*BEAT
    u=ease(sec,1.2,2.2)
    # The central field is deliberately magnified as an inset, never drawn
    # as a physically nested system. The two descriptions share no frames.
    if sec<1.62:
        title,meta,alpha='BARNARD 68','Gaia DR3   ·   1 arcmin radius',1-ease(sec,1.32,1.62)
    else:
        title,meta,alpha='BOSS DR12   /   CMASS SOUTH','Mao et al. (2017)   ·   Effective diameter',ease(sec,1.62,1.88)
    p.heading(3,title,meta)
    p.type=[(box,col,m,alpha) for box,col,m,_ in p.type]
    cx,cy=632,548
    base=Image.new('RGB',(816,816),B)
    fade=ease(sec,1.34,1.92)
    if fade>0:
        base.paste(sphere(t),(18,18))
        if fade<1:
            base=Image.blend(Image.new('RGB',base.size,B),base,fade)
    size=2*round((668+38*ease(sec,0,1.2))*.5*math.exp(-1.4*u))
    disk=sky_disk(size)
    if u>0:
        mask=Image.new('L',disk.size)
        m=ImageDraw.Draw(mask)
        m.ellipse((0,0,size-1,size-1),fill=255)
        if u>.50:
            d=ImageDraw.Draw(disk)
            d.ellipse((1,1,size-2,size-2),outline=mix(B,CYAN,ease(u,.50,.9)),width=3)
        base.paste(disk,(408-size//2,408-size//2),mask)
    else:
        base.paste(disk,(408-size//2,408-size//2))
    # Reserve the painted region excluding only the empty corners of the plate.
    p.im.paste(base,(cx-408,cy-408))
    if sec<1.76:
        p.reserve((224,194,1040,906),'star field')
        p.label(f"{cloud['refined_core_r1_0_stars']} stars inside the aperture",cx,914,33,CYAN,
                'demi',680,'c',alpha=1-ease(sec,1.28,1.60))
    else:
        p.reserve((310,214,954,884),'sphere')
        a=ease(sec,1.76,1.96)
        c=mix(B,CYAN,a)
        p.label('Barnard 68',L,757,33,CYAN,'bold',231,alpha=a)
        p.label('Enlarged inset',L,806,26,MUTED,'demi',230,alpha=a)
        h=size/2/math.sqrt(2)
        path=[(L,733),(cx-189,733),(cx-h,cy+h)]
        p.d.line(path,B,7)
        p.d.line(path,c,3)
        pin(p.d,cx-h,cy+h,6,c,w=1)
        box=p.label(f'{diam:.0f} million light-years',cx,911,36,LIGHT,'bold',484,'c',alpha=a)
        for start,stop,sign in [(cx-320,box[0]-19,1),(cx+320,box[2]+19,-1)]:
            p.rule(min(start,stop),925,max(start,stop),3,c)
            p.d.line((start,894,start,948),c,2)
            p.d.polygon([(start,926),(start+sign*16,918),(start+sign*16,934)],c)

    blocked=math.floor(cloud['refined_core_r1_0_optical_drop_pct']*10+.5)/10
    wide=cloud['assumed_distance_diameter_ly_range'][0]
    cards=[('Barnard 68 (Dust Cloud)',CYAN,f'{blocked:.1f}%','Stars blocked',f'{wide:.2f} ly','Wide at 125 pc',
            'Illusion: dense dust, not empty'),
           ('BOSS Void ID 6142',LILAC,f'{diam:.0f}M ly','Effective width',f'{deficit:.1f}%','Peak galaxy deficit',
            'Reality: true cosmic void')]
    for i,(heading,c,num,desc,num2,desc2,note) in enumerate(cards):
        y=150+419*i
        p.panel(y,y+387)
        p.label(heading,X+28,y+37,42,LIGHT,'bold',520)
        p.rule(X+28,y+106,R-28)
        p.reserve((X+286,y+138,X+288,y+266),'metric divider')
        p.d.rectangle((X+286,y+138,X+287,y+265),RULE)
        for j,(value,caption) in enumerate([(num,desc),(num2,desc2)]):
            x=X+28+276*j
            p.label(value,x,y+147,71,c,'bold',242,'l',57)
            p.label(caption,x,y+234,28,MUTED,'demi',242)
        p.label(note,X+28,y+313,32,c,'demi',520)
    return p

PAGES=(land_page,ocean_page,air_page,space_page)

def hud(p,k,t,weights):
    d=p.d
    # The progress track is one continuous 16 s ruler. Clear the completed
    # fill across the wrap, without popping from a full bar to an empty bar.
    x0,x1=64,1856
    p.rule(x0,111,x1,5,'#293750')
    progress=(x1-x0)*t/16
    fade=1-ease(t,15.86,16.14) if t>15 else 1-ease(t,-.14,.14)
    for i,color in enumerate(COLORS):
        a=x0+448*i
        if fade:
            d.rectangle((a,111,a+447,115),mix('#293750',color,fade))
        b=min(a+447,x0+progress)
        if b>=a:
            d.rectangle((a,111,b,115),color)
    alpha=ease(t,0,.14)*(1-ease(t,15.86,16))
    if alpha:
        pin(d,x0+progress,113,6,mix('#293750',LIGHT,alpha),w=1)
    p.reserve((L,38,L+55,86),'relief mark')
    for i in range(4):
        r=25-i*4
        d.ellipse((L+26-r,40+8*i,L+26+r,59+8*i),outline=mix(CYAN,MINT,i/3),width=3)
    p.label('SINKHOLES EVERYWHERE',L+71,49,34,LIGHT,'bold',473)
    for i,name in enumerate(NAMES):
        a=636+175*i
        w=weights[i]
        bg=mix('#152036',COLORS[i],w if i==k else w*.28)
        d.rounded_rectangle((a,32,a+162,91),29,bg,outline=mix('#293B55',COLORS[i],w),width=2)
        fg=INK if i==k else MUTED
        p.label(f'0{i+1}  {name}',a+81,52,25,fg,'bold',147,'c')
    col=tuple(round(sum(w*rgb(color)[j] for w,color in zip(weights,COLORS))) for j in range(3))
    d.rounded_rectangle((1416,32,R,91),14,'#101B2D',outline='#2A3A52',width=2)
    pin(d,1446,62,6,col,w=0)
    p.label(BADGES[k],1651,51,26,col,'demi',376,'c',alpha=.4+.6*ease(weights[k],.5,.96))
    p.rule(L,991,R)
    p.label('100% Real Government & Telescope Data  ·  DOI 10.5281/zenodo.25704218',
            L,1020,22,'#6B829E','demi',1200,minimum=20)
    m,_=ink('@rpinho_sci','demi',25,300)
    p.label('@rpinho_sci',1864,1044-m.height,25,'#8CA3BE','demi',300,'r')
    p.reserve((1239,150,1241,956),'divider')
    d.rectangle((1239,150,1240,955),'#27364D')
    p.write()

def frame(n):
    t=(n%COUNT)/FPS
    k=int(t//BEAT)
    s=t-BEAT*k
    weights=[0.]*4
    if HALF<=s<=BEAT-HALF:
        p=PAGES[k](s/BEAT)
        p.write()
        weights[k]=1
    else:
        # Signed seconds to the nearest cut, including cut zero. Keep the
        # outgoing and incoming cameras moving on both sides of the seam.
        dt=s if s<HALF else s-BEAT
        j=k if s<HALF else (k+1)%4
        i=(j-1)%4
        u=ease(dt,-HALF,HALF)
        weights[i],weights[j]=1-u,u
        prev=PAGES[i](1+dt/BEAT)
        nxt=PAGES[j](dt/BEAT)
        p=prev if dt<0 else nxt
        art=Image.blend(prev.im,nxt.im,u)
        # The data dissolves for the entire 280 ms. Dip annotations as a
        # unit between samples so neither glyphs nor card rules double up.
        mask=Image.new('L',(W,H))
        md=ImageDraw.Draw(mask)
        md.rectangle((L,198,END,881),255)
        for (x,y,r,b),_,_,_ in p.type:
            md.rectangle((x-16,y-12,r+16,b+12),0)
        mask=mask.filter(ImageFilter.GaussianBlur(6))
        p.write()
        opacity=ease(abs(dt+.026),0,.049)
        base=Image.blend(Image.new('RGB',(W,H),B),p.im,opacity)
        p.im=Image.composite(art,base,mask)
        p.d=ImageDraw.Draw(p.im)
    hud(p,k,t,weights)
    for box in ((0,0,W,22),(0,22,48,H),(1872,22,W,H),(0,1046,W,H)):
        assert p.im.crop(box).getextrema()==tuple((v,v) for v in rgb(B)),(n,box)
    return p.im

def sheet(images,path,width):
    height=width*9//16
    assert len(images)==4
    out=Image.new('RGB',(2*width,2*height),B)
    for i,im in enumerate(images):
        out.paste(im.resize((width,height),RES),((i%2)*width,(i//2)*height))
    out.save(path)

def inspect_movie(path):
    info=json.loads(sp.check_output(['ffprobe','-v','error','-count_frames','-show_streams',
                                    '-show_format','-of','json',str(path)]))
    vid,=info['streams']
    assert (vid['codec_type'],vid['codec_name'],vid['width'],vid['height'],vid['pix_fmt'],
            vid['r_frame_rate'],vid['avg_frame_rate'],int(vid['nb_frames']),int(vid['nb_read_frames'])
            )==('video','h264',W,H,'yuv420p','30/1','30/1',COUNT,COUNT)
    assert all(vid[key]=='bt709' for key in ('color_space','color_transfer','color_primaries'))
    assert float(vid['duration'])==float(info['format']['duration'])==16
    with path.open('rb') as f:
        header=f.read(128*1024)
        assert 0<header.index(b'moov')<header.index(b'mdat')
    print('ffprobe: H.264 1920x1080 30 fps, 480 decoded frames, 16.000 s, '
          'yuv420p BT.709, 0 audio streams. faststart verified.')

def extract():
    shots=[]
    print(f'{MOVIE}  {MOVIE.stat().st_size:,} bytes')
    for sec in QC:
        name=HERE/f'qc_loop_{sec:02d}s.png'
        sp.run(['ffmpeg','-v','error','-y','-ss',str(sec),'-i',str(MOVIE),'-frames:v','1',
                '-update','1',str(name)],check=True)
        with Image.open(name) as im:
            assert im.size==(W,H)
            shots.append(im.convert('RGB'))
        print(name)
    sheet(shots,SHEET,960)
    print(SHEET)

def encode(tmp):
    out=Path(tmp)/MOVIE.name
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
         '-s:v',f'{W}x{H}','-r',str(FPS),'-i','pipe:0','-map','0:v:0','-an',
         '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,'
               'setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709',
         '-colorspace','bt709','-x264-params','colorprim=bt709:transfer=bt709:colormatrix=bt709',
         '-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-preset','medium',
         '-crf','16','-pix_fmt','yuv420p','-g','120','-frames:v',str(COUNT),
         '-movflags','+faststart+write_colr',str(out)]
    start=time.monotonic()
    with sp.Popen(cmd,stdin=sp.PIPE) as pipe:
        for n in range(COUNT):
            pipe.stdin.write(frame(n).tobytes())
            if (n+1)%60==0:
                print(f'{n+1:3d} / {COUNT}   {time.monotonic()-start:.1f}s',flush=True)
        pipe.stdin.close()
        if pipe.wait():
            raise RuntimeError('FFmpeg encoding failed')
    elapsed=time.monotonic()-start
    inspect_movie(out)
    out.replace(MOVIE)
    print(f'Render time: {elapsed:.2f} s')

def main():
    if not __debug__:
        raise RuntimeError('Run without -O so all layout and data assertions are enabled.')
    if '--verify' in sys.argv:
        inspect_movie(MOVIE)
        extract()
        return
    load()
    with tempfile.TemporaryDirectory(dir=HERE,prefix='.loop_') as tmp:
        compile_shader(tmp)
        if '--preview' in sys.argv:
            sheet([frame(sec*FPS) for sec in QC],Path('/tmp/loop_preview.png'),960)
        else:
            encode(tmp)
            extract()

if __name__=='__main__':
    main()

