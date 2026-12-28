#!/usr/bin/env python3
"""Vertical field atlas. Run with ../../blue_holes_2026/.venv/bin/python render_cinema_v1_9x16.py
Requires the adjacent data trees, macOS fonts, clang++, FFmpeg and ffprobe.
Use --preview to inspect the layouts without encoding the movie.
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
MOVIE = HERE / 'sinkholes_everywhere_cinema_v1_9x16.mp4'
WAV = HERE / 'vo_charon_lufs16.wav'
os.environ.setdefault('MPLCONFIGDIR', str(Path(tempfile.gettempdir()) / 'millhopper_mpl'))
import numpy as np
import rasterio
from rasterio.windows import Window
from pyproj import Transformer
from scipy.ndimage import gaussian_filter
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageColor
from matplotlib.colors import LinearSegmentedColormap

W,H,FPS = 1080,1920,30
B='#0B1120'
WHITE='#FFFFFF'
INK='#0F172A'
LIGHT='#F6F9FF'
MUTED='#B5C5DA'
RULE='#34435B'
PANEL='#131F33'
MINT,CYAN,PEACH,LILAC = COLORS = ('#A2EDAE','#55EAF4','#FFAF65','#C2ADFF')
NAMES=['LAND','OCEAN','AIR','SPACE']
URL='github.com/rpinho/earth/tree/main/sinkholes_everywhere_2026'
DOI='Zenodo DOI: 10.5281/zenodo.25704218 · 100% Open Data'
L,R=76,1004
QC=[0,7,15,23,28]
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
    w,h=924, (624 if sea else 500)
    if sea:
        z=bathy
        angle=math.radians(11+44*t)
        elev=math.radians(40+5*t)
        scale_z=4/8
        side=0
        profile=None
    else:
        # Gradually peel away the southern half to the exact floor row.
        cut=55*(1-ease(t,0,.51))
        iy=250+int(cut)
        f=cut-int(cut)
        profile=dem[iy,125:376]*(1-f)+dem[iy+1,125:376]*f
        z=np.vstack([dem[119:iy,125:376],profile,np.full(251,8.)])
        angle=math.radians(-16+27*t)
        elev=math.radians(30+6*t)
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
    name,n={'heavy':('Avenir Next',8),'bold':('Avenir Next',0),'text':('Avenir Next',2),
            'cond':('Avenir Next Condensed',0),'black':('Avenir Next Condensed',8),
            'mono':('Menlo',0),'sans':('HelveticaNeue',10)}[style]
    return ImageFont.truetype('/System/Library/Fonts/'+name+'.ttc',size,index=n)

@lru_cache(300)
def ink(s,style,size,width):
    f=face(style,size)
    left,top,r,b=f.getbbox(s)
    if r-left>width:
        size=max(30,int(size*width/(r-left)))
        f=face(style,size)
        left,top,r,b=f.getbbox(s)
    assert size>=30 and (r-left)<=width+2,(s,size,r-left,width)
    m=Image.new('L',(r-left+8,b-top+8))
    ImageDraw.Draw(m).text((4-left,4-top),s,font=f,fill=255)
    return m.crop(m.getbbox()),size

class Page:
    """All text positions specify the top of visible ink."""
    def __init__(self,bg=B):
        self.im=Image.new('RGB',(W,H),bg)
        self.d=ImageDraw.Draw(self.im)
        self.boxes=[]
    def label(self,s,x,y,size,color=LIGHT,style='bold',width=928,align='l',minimum=30):
        m,sz=ink(s,style,size,width)
        assert sz>=minimum,(s,sz)
        x=round(x-{'l':0,'c':.5,'r':1}[align]*m.width)
        y=round(y)
        box=(x,y,x+m.width,y+m.height)
        assert 72<=x and box[2]<=1009 and 185<=y and box[3]<=1581,(s,box)
        for a,b,c,d,name in self.boxes:
            assert x>=c or y>=d or box[2]<=a or box[3]<=b,(name,s)
        self.boxes.append((*box,s))
        self.im.paste(color,box,m)
        return box
    def rule(self,y,color=RULE,x=L,end=R,h=2):
        self.d.rectangle((x,y,end,y+h-1),color)
    def header(self,k,source,title):
        col=COLORS[k]
        self.d.rounded_rectangle((L,196,L+76,255),radius=10,fill=col)
        self.label(f'0{k+1}',L+38,213,34,INK,'bold',68,'c')
        self.label(NAMES[k],176,209,45,col)
        self.label(source,R,214,34,MUTED,'text',600,'r')
        self.rule(284)
        self.label(title,L,330,96,LIGHT,'bold',928,'l',62)
    def metric(self,x,y,value,caption,color,width=435):
        self.label(value,x,y,101,color,'bold',width,'l',78)
        self.label(caption,x,y+100,33,MUTED,'text',width)
    def merge(self,im,x,y):
        assert x>=72 and x+im.width<=1008 and y>=185 and y+im.height<=1580
        self.im.paste(im,(x,y))

def pin(d,x,y,r,col,border=B,w=3):
    d.ellipse((x-r,y-r,x+r,y+r),fill=col,outline=border,width=w)

def land_page(t):
    p=Page()
    p.header(0,'USGS 3DEP  ·  1 m LiDAR','Devil’s Millhopper')
    p.metric(L,458,f"{land['tile_scale_d4_escape_relief_ft']:.1f} ft",'Depth to spill level',MINT)
    p.metric(590,458,f"{land['pit_max_slope_deg_sigma1_5m']:.1f}°",'Steepest wall',MINT,410)
    im,z,x,y=relief(False,t)
    p.merge(im,78,610)
    # The front lip and the chart share the exact same interpolated row.
    u=ease(t,.05,.96)
    j=250*u
    sx=78+np.interp(j,np.arange(251),x)
    sy=610+np.interp(j,np.arange(251),y)
    pin(p.d,sx,sy,10,WHITE)
    p.label('CROSS SECTION',L,1127,30,MINT)
    p.label('250 m across  ·  3D height at 1.34×',R,1127,30,MUTED,'text',612,'r')
    end=996  # Allow for the 10 px radius of the profile cursor.
    for baseline,tag in ((1194,'0 ft'),(1290,'111 ft')):
        p.label(tag,176,baseline-11,30,MUTED,'text',100,'r')
        p.rule(baseline,RULE,200,end)
    xs=np.linspace(200,end,len(z))
    ys=1194+96*(spill-z)/(spill-dem.min())
    points=list(zip(xs,ys))
    p.d.polygon(points+[(end,1310),(200,1310)],'#193A3C')
    p.d.line(points,MINT,width=4,joint='curve')
    px=200+(end-200)*u
    py=np.interp(px,xs,ys)
    p.d.line((px,1174,px,1310),WHITE,width=2)
    pin(p.d,px,py,10,WHITE)
    p.rule(1336)
    p.label('Mammoth Cave, KY',L,1370,41,LIGHT,'bold',446)
    p.label(f'6 rural dolines  ·  {min(ky):.0f}-{max(ky):.0f} ft',R,1375,34,MINT,'bold',455,'r')
    for i,val in enumerate(ky):
        a=L+488*(i//3)
        b=1440+(i%3)*45
        p.rule(b,RULE,a,a+330,13)
        q=ease(t,.01+i*.017,.22+i*.017)
        p.rule(b,MINT,a,a+330*val/90*q,13)
        p.label(f'{val:.1f}',a+432,b-5,32,LIGHT,'text',92,'r')
    return p.im

def ocean_page(t):
    p=Page()
    p.header(1,'NOAA  ·  BlueTopo','Pourtales C1')
    p.metric(L,458,f"{c1['background_relief_ft']:.1f} ft",'Seafloor drop',CYAN)
    p.metric(542,458,f"−{c1['floor_depth_m']*-1:.1f} m",'Floor elevation',CYAN,461)
    p.merge(relief(True,t)[0],78,600)
    p.label('1.2 km across',L,1235,31,MUTED,'text',390)
    p.label('4× vertical exaggeration',R,1235,31,MUTED,'text',510,'r')
    p.rule(1302)
    n=wave['rejected_total_among_eligible']
    total=wave['dedup_eligible_native_ge15m_60_to_1800m']
    for i,(val,cap,sub) in enumerate([(f'{pr:.1f} ft','West Puerto Rico','3 m lidar pit'),
            (f'{100*n/total:.1f}%','Raw pits rejected',f'as glitches ({n}/{total})')]):
        x=L+478*i
        p.d.rounded_rectangle((x,1336,x+450,1564),radius=20,fill=PANEL)
        p.label(val,x+26,1365,86,CYAN,'bold',400,'l',78)
        p.label(cap,x+26,1458,37,LIGHT,'bold',400)
        p.label(sub,x+26,1508,34,MUTED,'text',400)
    return p.im

# Native one-degree cells, with a separate Natural Earth outline for orientation.
MW,MH=924,500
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
    if outline.exists():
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
    return im.resize((MW,MH),RES)

def target(im,x,y,r,phase):
    pad=112
    s=3
    a=Image.new('RGBA',(pad*2*s,)*2)
    d=ImageDraw.Draw(a)
    m=pad*s
    for rad,col,w in [(r+phase*32,(255,185,116,round(230*(1-phase))),3),
                      (r,B,7),(r,WHITE,3)]:
        v=rad*s
        d.ellipse((m-v,m-v,m+v,m+v),outline=col,width=w*s)
    for i in range(4):
        u,v=round(math.cos(i*math.pi/2)),round(math.sin(i*math.pi/2))
        for color,width in [(INK,8),(WHITE,4)]:
            d.line([(m+u*dist*s,m+v*dist*s) for dist in (r-10,r+13)],color,width*s)
    a=a.resize((pad*2,pad*2),RES)
    im.paste(a,(round(x)-pad,round(y)-pad),a)

def air_page(t):
    p=Page()
    p.header(2,'FAA  ·  Pilot reports','Severe turbulence')
    p.label(f"{air['total_valid_pireps_global']/1e6:.2f}M FAA PIREPs worldwide",L,456,42,LIGHT,'text')
    p.label(f"{air['conus_valid_pireps']/1e6:.2f}M in US region  ·  1° × 1° cells  ·  ≥ 1,000 reports per cell",
            L,522,33,MUTED,'text')
    p.merge(map_layer(),78,598)
    x,y=mapxy(-116.5,33.5)
    x+=78
    y+=598
    lock=ease(t,0,.31)
    target(p.im,x,y,73-44*lock,(t*4)%1)
    p.label('Severe reports per 1,000',L,1140,32,MUTED,'text',397)
    for i,val in enumerate(BINS):
        ax=496+i*73
        p.rule(1138,HEAT[i],ax,ax+66,13)
        p.label(str(val)+('+' if i==6 else ''),ax+33,1166,30,LIGHT,'text',66,'c')
    p.rule(1230)
    p.label('Banning Pass',L,1280,69,LIGHT,'bold',550,'l',62)
    p.label('Near Los Angeles, CA',R,1300,34,MUTED,'text',390,'r')
    p.metric(L,1396,f'{hot/avg:.1f}x','US RATE',PEACH)
    p.metric(558,1396,f'{hot:.1f}','/ 1,000 reports',PEACH)
    return p.im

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

def barnard(t):
    p=Page()
    p.header(3,'ESA  ·  Gaia DR3','Barnard 68')
    size=round(842+60*ease(t,21.48,23.8))
    if t>23.8:
        size=round(902*math.exp(-3.7*ease(t,23.8,24.68)))
    disk=sky_disk(size)
    p.merge(disk,540-size//2,866-size//2)
    p.label('1 arcmin radius',540,1290,32,CYAN,'text',420,'c')
    p.rule(1353)
    blocked=math.floor(cloud['refined_core_r1_0_optical_drop_pct']*10+.5)/10
    p.metric(L,1402,f'{blocked:.1f}%','STARS BLOCKED',LILAC)
    p.metric(570,1402,f"{cloud['assumed_distance_diameter_ly_range'][0]:.2f} LY",'DUST CLOUD WIDTH',LILAC,433)
    return p.im

@lru_cache(None)
def sphere_base():
    y,x=np.ogrid[-450:450,-450:450]
    r=np.hypot(y,x)
    f=np.clip(1-r/351,0,1)
    bloom=np.exp(-(abs(r-351)/32)**1.4)
    lum=bloom*.5+np.where(r<351,.12+.7*np.exp(-f*6),0)
    return Image.fromarray(np.uint8(rgb(B)+lum[:,:,None]*[54,38,105]))

def void_diagram(t):
    p=Page()
    p.header(3,'BOSS DR12  ·  CMASS South','Cosmic void')
    p.label('ID 6142',R,358,40,LILAC,'bold',230,'r')
    # Equivalent-volume sphere from the catalog Reff, not a galaxy image.
    plate=sphere_base().resize((1800,1800))
    d=ImageDraw.Draw(plate)
    radius=diam/2*.8
    rot=.26*(t-24)
    phi=np.linspace(0,math.tau,320)
    def curve(x,y,z):
        proj_y=.93*y+.36756*z
        pts=np.column_stack((900+2*radius*x,900+2*radius*proj_y))
        d.line([tuple(q) for q in pts],fill='#7564B3',width=3,joint='curve')
    for lam in np.linspace(0,math.pi,12,endpoint=False)+rot:
        curve(np.cos(phi)*np.cos(lam),np.sin(phi),np.cos(phi)*np.sin(lam))
    for v in np.arange(-75,76,15)*math.pi/180:
        curve(np.cos(v)*np.cos(phi),np.full_like(phi,np.sin(v)),np.cos(v)*np.sin(phi))
    u=radius*2
    d.ellipse((900-u,900-u,900+u,900+u),outline=LILAC,width=7)
    # Preserve the diameter callout as the camera comes to rest.
    d.rounded_rectangle((325,690,1475,1110),radius=66,fill=B)
    d.line((900-u,900,325,900),CYAN,6)
    d.line((1475,900,900+u,900),CYAN,6)
    for j in [-1,1]:
        a=900+j*u
        d.polygon([(a,900),(a-j*35,882),(a-j*35,918)],fill=CYAN)
    size=866+round(64*(1-ease(t,24.10,26.2)))
    p.merge(plate.resize((size,size),RES),540-size//2,872-size//2)
    p.label(f'{diam:.0f} MILLION',540,809,88,LIGHT,'bold',528,'c',78)
    p.label('LIGHT-YEARS WIDE',540,900,43,CYAN,'bold',530,'c')
    p.label('Effective diameter',540,1288,32,MUTED,'text',500,'c')
    p.rule(1353)
    p.label(f'{deficit:.1f}% DEFICIT',L,1395,94,LILAC,'bold',928,'l',78)
    p.label('At the point of lowest galaxy density',L,1509,37,LIGHT,'text')
    return p.im

def space_page(t):
    if t<=24.00: return barnard(t)
    if t>=24.75: return void_diagram(t)
    # Shrink the observed field through the center of a wire sphere. Keep
    # independent type masks so the two sets of figures never overlap.
    old=barnard(t)
    new=void_diagram(t)
    out=Image.new('RGB',(W,H),B)
    for box in [(0,0,400,286),(400,0,W,286),(0,286,W,419),(0,1270,W,H)]:
        if box[2]==400:
            out.paste(old.crop(box),box)
        else:
            u=ease(t,24.20,24.43) if t<24.43 else 1-ease(t,24.43,24.63)
            base=old if t<24.43 else new
            out.paste(Image.blend(base.crop(box),out.crop(box),u),box)
    mid=(0,419,W,1270)
    caption=(256,787,824,962)
    new.paste(Image.blend(Image.new('RGB',(568,175),B),new.crop(caption),
                          ease(t,24.54,24.75)),caption)
    sphere=Image.blend(out.crop(mid),new.crop(mid),ease(t,24.02,24.46))
    sky=Image.blend(out.crop(mid),old.crop(mid),1-ease(t,24.38,24.54))
    out.paste(ImageChops.lighter(sphere,sky),mid)
    return out

@lru_cache(None)
def thumbnails():
    heat=map_layer().copy()
    x,y=mapxy(-116.5,33.5)
    target(heat,x,y,43,.4)
    return [relief(False,.58)[0],relief(True,.56)[0],heat,sky_disk(700)]

def title(p,color,offset=0):
    p.label('SINKHOLES',540,219+offset,170,color,'heavy',928,'c',62)
    p.label('EVERYWHERE',540,358+offset,170,color,'heavy',928,'c',62)

def hook(t):
    p=Page(WHITE)
    title(p,INK)
    p.label('REAL GOVERNMENT SENSORS',540,520,52,INK,'bold',925,'c')
    for i,(name,accent,src,pic) in enumerate(zip(NAMES,COLORS,
              ('USGS','NOAA','FAA','GAIA'),thumbnails())):
        x=L+476*(i%2)
        y=653+453*(i//2)
        start=(3.33,3.78,4.22,4.66)[i]
        u=ease(t,start-.14,start+.17)
        p.d.rounded_rectangle((x,y,x+452,y+425),radius=22,fill=B)
        # A small, continuous push into each primary-data plate.
        plate=Image.new('RGB',(448,306),B)
        side=[414,411,409,290][i]
        width=round(side*(.94+.056*ease(t,0,5.2)+.038*u))
        view=pic.resize((width,round(width*pic.height/pic.width)),RES)
        plate.paste(view,((448-width)//2,(306-view.height)//2))
        p.merge(plate,x+2,y+16)
        p.rule(y+325,RULE,x+22,x+430)
        p.d.rounded_rectangle((x+22,y+346,x+202,y+405),radius=11,fill=mix('#23334B',accent,u))
        p.label(name,x+112,y+363,36,mix(LIGHT,INK,u),'bold',158,'c')
        p.label(src,x+423,y+364,32,mix(MUTED,accent,u),'text',182,'r')
        p.rule(600,mix('#D1D9E3',accent,u),L+234*i,L+234*i+225,8)
    return p.im

@lru_cache(None)
def close_page():
    p=Page()
    title(p,LIGHT)
    p.label('REAL GOVERNMENT SENSORS',540,522,52,MUTED,'bold',928,'c')
    # A single strip in the same reading order as the opening spread.
    for i,(name,color,val,pic) in enumerate(zip(NAMES,COLORS,
             (f"{land['tile_scale_d4_escape_relief_ft']:.0f} ft",f"{c1['background_relief_ft']:.0f} ft",
              f'{hot/avg:.1f}x',f'{diam:.0f}M ly'),thumbnails())):
        x0,x1=[(76,285),(303,512),(530,722),(740,1004)][i]
        cx=(x0+x1)//2
        p.rule(698,color,x0,x1,7)
        p.label(name,cx,751,34,color,'bold',188,'c')
        view=pic.copy()
        view.thumbnail((x1-x0,188),RES)
        p.merge(view,cx-view.width//2,924-view.height//2)
        p.label(val,cx,1050,78,LIGHT,'cond',x1-x0+1,'c',78)
    p.rule(1200)
    p.label('DATA & CODE',L,1270,42,CYAN,'bold')
    p.label(URL,L,1361,35,LIGHT,'cond',928)
    p.label(DOI,L,1461,34,MUTED,'text',928)
    return p.im

def frame(n):
    t=n/FPS
    if t<5.34:
        im=hook(t)
    elif t<10.12:
        im=land_page((t-5.34)/4.78)
    elif t<16.14:
        im=ocean_page((t-10.12)/6.02)
    elif t<21.48:
        im=air_page((t-16.14)/5.34)
    elif t<26.20:
        im=space_page(t)
    else:
        im=close_page().copy()
    if 5.10<t<5.45:
        bg=Image.new('RGB',(W,H),mix(WHITE,B,ease(t,5.10,5.45)))
        f=1-ease(t,5.1,5.34) if t<5.34 else ease(t,5.34,5.45)
        # Blend foreground separately so the paper itself follows the
        # full 350 ms tone ramp even as the opening type fades away.
        base=Image.new('RGB',(W,H),WHITE if t<5.34 else B)
        fg=Image.blend(base,im,f)
        if t<5.34:
            im=ImageChops.subtract(fg,ImageChops.subtract(base,bg))
        else:
            im=ImageChops.add(fg,ImageChops.subtract(bg,base))
    # Only the requested signature sits outside the chart safe area.
    mark,_=ink('@rpinho_sci','text',32,300)
    x=1016-mark.width
    y=126-mark.height//2
    im.paste(('#526077' if t<5.20 else INK) if t<5.28 else (WHITE if t<5.4 else '#A1B4CC'),(x,y,x+mark.width,y+mark.height),mark)
    # Check for stray moving geometry too, before any codec edge ringing.
    base=im.getpixel((1,1))
    for box in ((0,0,1080,100),(0,100,800,155),(0,155,1080,185),
                (0,185,72,1581),(1009,185,1080,1581),(0,1581,1080,1920)):
        ext=im.crop(box).getextrema()
        assert all(low==high==ref for (low,high),ref in zip(ext,base)),(n,box,ext)
    return im

def sheet(images,path,width):
    height=round(width*H/W)
    out=Image.new('RGB',(width*len(images)+6*(len(images)-1),height),'#28364A')
    for i,im in enumerate(images):
        out.paste(im.resize((width,height),RES),(i*(width+6),0))
    out.save(path)

def verify():
    info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format',
                                    '-of','json',str(MOVIE)]))
    vid,aud=info['streams']
    assert (vid['codec_name'],vid['width'],vid['height'],vid['pix_fmt'],vid['r_frame_rate'],
            int(vid['nb_frames']))==('h264',1080,1920,'yuv420p','30/1',870)
    assert aud['codec_name']=='aac' and int(aud['sample_rate'])==48000
    for stream in (vid,aud,info['format']):
        assert abs(float(stream['duration'])-29)<.001,stream
    print('MP4 verified: 870 H.264 frames, 1080x1920, 30 fps, AAC stereo 48 kHz, 29.000 s')
    shots=[]
    for t in QC:
        path=HERE/f'qc_{t:02d}s.png'
        sp.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',str(MOVIE),'-frames:v','1',
                '-update','1',str(path)],check=True)
        with Image.open(path) as im:
            assert im.size==(W,H)
            shots.append(im.convert('RGB'))
    sheet(shots,HERE/'contact_sheet_5panel.png',432)
    print('QC frames and contact sheet extracted from encoded video.')

def encode(tmp):
    out=Path(tmp)/MOVIE.name
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
         '-s:v','1080x1920','-r','30','-i','pipe:0','-i',str(WAV),'-map','0:v:0','-map','1:a:0',
         '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709',
         '-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-preset','medium',
         '-crf','19','-pix_fmt','yuv420p','-force_key_frames','5.34,10.12,16.14,21.48,24.45,26.2',
         '-af','apad=whole_dur=29,atrim=duration=29','-c:a','aac','-b:a','192k','-ar','48000',
         '-movflags','+faststart','-t','29',str(out)]
    start=time.monotonic()
    with sp.Popen(cmd,stdin=sp.PIPE) as pipe:
        for n in range(FPS*29):
            pipe.stdin.write(frame(n).tobytes())
            if n%90==0:
                print(f'{n:3d} / 870   {time.monotonic()-start:.1f}s elapsed',flush=True)
        pipe.stdin.close()
        if pipe.wait(): raise RuntimeError('FFmpeg encoding failed')
    out.replace(MOVIE)

def main():
    if '--verify' in sys.argv:
        verify()
        return
    load()
    with tempfile.TemporaryDirectory(dir=HERE,prefix='.cinema_') as tmp:
        compile_shader(tmp)
        if '--preview' in sys.argv:
            sheet([frame(round(t*FPS)) for t in [0,5,7,15,19,23,25,28]],
                  Path('/tmp/sinkholes_preview.png'),324)
        else:
            encode(tmp)
            verify()

if __name__=='__main__':
    main()
