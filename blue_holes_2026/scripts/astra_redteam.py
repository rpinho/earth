"""Independent raster audit. Run from repo root with .venv/bin/python scripts/astra_redteam.py."""
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter
import numpy as np
from scipy import ndimage as nd
import rasterio as rio
from pyproj import Geod, Transformer
from matplotlib import use
use('Agg')
import matplotlib.pyplot as plt
from matplotlib.path import Path as Polygon

R = Path('results')
C = json.loads((R/'verified_karst_candidates.json').read_text())
K = json.loads((R/'calibration_results.json').read_text())
G = Geod(ellps='WGS84')
# Reed table as published in the SAFMC appendices, Table 2. Degrees and decimal minutes.
refs = {k:[24+a/60,-b-c/60] for k,a,b,c in [
    ('A3',42.4573,80,31.0513),('A4',44.71,80,27.59),('KW',21.8038,81,50.7397),
    ('MS',15.3289,80,54.2705),('JS',16.4241,81,2.1846)]}
# FLoSEE II, Leg 2 station endpoints, stations 18, 19, 20 and 26.
other = {k:[24+a/60,-b-c/60] for k,a,b,c in [
    ('18a',43.9444,80,28.1576),('18b',44.372,80,27.7402),
    ('19a',44.835,80,25.2704),('19b',45.2032,80,25.1402),
    ('20a',42.7611,80,31.1647),('20b',42.9882,80,31.2514),
    ('26a',20.8432,81,51.6737),('26b',20.1985,81,51.7227)]}
# 50 CFR 622.224, Pourtales Terrace. Rhumb lines on Mercator.
# Southern EEZ segment approximated by chord, far from all nine candidates.
mercator=Transformer.from_crs(4326,3395,always_xy=True)
hapc = Polygon([mercator.transform(-b-c/60-d/3600,24+m/60+s/3600) for m,s,b,c,d in [
    (20,12,80,43,50),(33,42,80,34,23),(37,45,80,31,20),(47,18,80,23,8),
    (51,8,80,27,58),(42,52,80,35,51),(29,44,80,49,45),(15,4,81,7,52),(10,55,80,58,11)]])
rat={}
def load(c, extent):
    tile=c['tile']
    path=Path('data/tiles')/(tile+'.tiff')
    tab=ET.parse(str(path)+'.aux.xml').find(".//PAMRasterBand[@band='3']/GDALRasterAttributeTable")
    names=[n.findtext('Name') for n in tab.findall('FieldDefn')]
    rows=[dict(zip(names,[v.text for v in row.findall('F')])) for row in tab.findall('Row')]
    with rio.open(path) as src:
        assert src.descriptions==('Elevation','Uncertainty','Contributor')
        t=Transformer.from_crs(4326,src.crs,always_xy=True)
        i,j=src.index(*t.transform(c['lon'],c['lat']))
        p=src.res[0]
        h=round(extent/p)
        z,u,id0=src.read(window=rio.windows.Window(j-h,i-h,2*h+1,2*h+1),boundless=True).astype(float)
    ids=np.where(np.isfinite(id0),id0,-1).astype(int)
    rat[tile]={int(row['value']):{k:row[k] for k in ('source_survey_id','survey_date_start','survey_date_end',
        'coverage','bathy_coverage','feature_size')} for row in rows}
    assert set(np.unique(ids)) <= set(rat[tile])|{-1}
    x,y=np.meshgrid(np.arange(-h,h+1)*p,np.arange(h,-h-1,-1)*p)
    meta=dict(tile=tile,lat=c['lat'],lon=c['lon'],pixel_m=p,row=i,col=j,point_z_m=z[h,h],point_id=int(ids[h,h]),point_u_m=u[h,h])
    return meta,z,u,ids,x,y,np.hypot(x,y)
def km(c,ll):
    return G.inv(c['lon'],c['lat'],ll[1],ll[0])[2]/1000
def counts(v):
    return {str(i):int(n) for i,n in zip(*np.unique(v,return_counts=True))}
def quant(v,ps=(50,95,100)):
    return np.nanpercentile(v,ps).tolist() if v.size else None
def wfs(c,orig):
    a,z,u,ids,x,y,r=load(c,1000)
    ok=(z<-.5)&(z>-2000)
    lo,md,hi=quant(z[ok],[0,50,100])
    center=ids[(np.maximum(abs(x),abs(y))<=200)&(ids>=0)]
    sids=[rat[a['tile']][int(i)]['source_survey_id'] for i in np.unique(center)]
    a.update(name=orig['name'],offset_km=km(orig,[a['lat'],a['lon']]),valid=int(ok.sum()),total=z.size,
             square_min_med_max_m=[lo,md,hi],drop_m=md-lo,box200_counts=counts(center),box1000_counts=counts(ids[ok]),
             surveys_box200=sids,radial={})
    for rad in [50,200,1000]:
        mask=r<=rad
        m=mask&np.isfinite(z)
        a['radial'][rad]=dict(n=int(m.sum()),total=int(mask.sum()),min_med_max_m=quant(z[m],[0,50,100]),
                            counts=counts(ids[m]),u_m=quant(u[m]))
    if c is orig:
        a['matches']=all(abs(val-orig[k])<=.0051 for k,val in zip(
            ['z_at_pt_m','local_1km_min_m','local_1km_med_m','local_1km_max_m','local_drop_m'],
            [a['point_z_m'],lo,md,hi,md-lo])) and sids==orig['surveys']
    return a

structure=np.ones((3,3),bool)
def connected(mask):
    n=mask.shape[0]//2
    labels,_=nd.label(mask,structure)
    return (labels==labels[n,n])&mask
def spill(z,mask):
    # Lowest possible maximum on any eight-neighbor path out of mask.
    edge=mask&~nd.binary_erosion(mask,structure)
    bot=z[z.shape[0]//2,z.shape[1]//2]
    l,h=bot,z[mask].max()
    for _ in range(18):
        mid=(l+h)/2
        if (connected(mask&(z<=mid))&edge).any(): h=mid
        else: l=mid
    return h-bot
def bearing(x,y): return np.degrees(np.arctan2(x,y))%360
def shape(m,x,y):
    xy=np.array([x[m],y[m]])
    eig,v=np.linalg.eigh(np.cov(xy))
    az=bearing(*v[:,1])%180
    cx,cy=xy.mean(axis=1)
    return dict(n=int(m.sum()),diameter_m=32*np.sqrt(m.sum()/np.pi),aspect=np.sqrt(eig[1]/eig[0]),
                axis_deg=az,delta45_deg=abs((az-45+90)%180-90),offset_m=np.hypot(cx,cy),
                floor_from_centroid_deg=bearing(-cx,-cy),ne_span_m=np.ptp((x[m]+y[m])/np.sqrt(2)),
                cross_span_m=np.ptp((x[m]-y[m])/np.sqrt(2)))
def audit(c,code,ax):
    a,z,u,ids,x,y,r=load(c,1360 if code=='K19' else 1200)
    assert np.isfinite(z).all()
    a.update(id=code,distances_km={k:km(c,v) for k,v in {**refs,**other}.items()},
             hapc=bool(hapc.contains_point(mercator.transform(a['lon'],a['lat']))))
    table=rat[c['tile']]
    def select(f):
        return np.isin(ids,[k for k,d in table.items() if f(d['source_survey_id'])])
    w=select(lambda s:s.startswith('W00424_'))
    q=select(lambda s:s.startswith('W00406_'))
    anchor=select(lambda s:s.startswith(('W00424_MB_16m','W00406_MB_16m')))
    fam=np.where(w,1,np.where(q,2,0))
    mb=w|q
    # Median annulus baseline. Recenter only the reference to its nearest-area minimum.
    if code in ('MS','K19'):
        i,j=np.unravel_index(np.argmin(np.where(r<=(350 if code=="MS" else 500),z,np.inf)),z.shape)
        a.update(recenter_east_m=x[i,j],recenter_north_m=y[i,j])
        x=x-x[i,j];y=y-y[i,j];r=np.hypot(x,y)
    else:
        assert abs(a['point_z_m']-c['bottom_depth_m'])<.006
        a.update(input_diameter_m=c['halfmax_diam_m'],input_drop_m=c['depth_drop_m'])
    i,j=np.unravel_index(np.argmin(r),r.shape)
    assert anchor[i,j]
    bot=z[i,j]
    bg=(r>=600)&(r<=900)&mb
    bgz=np.median(z[bg])
    a.update(bottom_m=bot,bg_m=bgz,drop_m=bgz-bot,bg_p10_p90_m=quant(z[bg],[10,90]),
             bg_mb_frac=bg.sum()/((r>=600)&(r<=900)).sum(),
             alt_bg_m=[np.median(z[(r>=d)&(r<=d+200)&mb]) for d in (400,800)])
    radius=c.get('halfmax_diam_m',700)/2
    # All adjacent pixel pairs, separating repeat lattice changes from survey changes.
    zones={'floor':r<=.5*radius,'wall':(r>.5*radius)&(r<=1.25*radius),
           'rim':(r>1.25*radius)&(r<=2*radius),'outer':bg}
    a['zones']={}
    for k,m in zones.items():
        a['zones'][k]=dict(ids=counts(ids[m]),z_m=quant(z[m],[0,50,100]),u_m=quant(u[m]),
            u_anchor_m=quant(u[m&anchor]),u_by_id={str(t):quant(u[m&(ids==t)]) for t in np.unique(ids[m])})
    a['anchor_drop_m']=np.median(z[bg&anchor])-bot
    a['campaign_only']={}
    for name,mask in [('W00424',w&anchor),('W00406',q&anchor)]:
        if (mask&zones['floor']).any():
            b=z[mask&zones['rim']]
            a['campaign_only'][name]=dict(rim_n=b.size,floor_n=int((mask&zones['floor']).sum()),
                rim_median_minus_floor_min_m=np.median(b)-z[mask&zones['floor']].min() if b.size else None)
    edges={k:[] for k in ['id','campaign','external','same_id']}
    for axis in [0,1]:
        def nextcell(v):return np.roll(v,-1,axis)
        valid=(r<=2*radius)&(nextcell(r)<=2*radius)
        dz=abs(z-nextcell(z))
        for name,test in [('id',ids!=nextcell(ids)),('same_id',ids==nextcell(ids)),
                          ('campaign',fam*nextcell(fam)==2),('external',mb!=nextcell(mb))]:
            f=valid&test
            edges[name].extend(zip(dz[f],np.minimum(r,nextcell(r))[f]))
    a['edges']={}
    for name,ls in edges.items():
        arr=np.array(ls)
        a['edges'][name]=dict(n=len(ls),abs_step_m=quant(arr[:,0]),nearest_m=arr[:,1].min(),
            max_step_at_m=arr[arr[:,0].argmax(),1]) if ls else dict(n=0)
    # Measure nearest external and cross-survey boundaries even beyond nominal rim.
    a['nearest_other_m']=np.min(r[~mb],initial=np.inf) if (~mb).any() else None
    a['nearest_other_campaign_m']=r[mb&(fam!=fam[i,j])].min() if (mb&(fam!=fam[i,j])).any() else None
    # Native grid phase at minimum. Half-depth support and spill use only 16 m contributor cells.
    cut=np.s_[i-124:i+125:2,j-124:j+125:2]
    X,Y,Z,D,A=(v[cut] for v in (x,y,z,r,anchor))
    assert Z.shape==(125,125) and Z[62,62]==bot
    a['phase_fraction_500']=A[D<=500].mean()
    a['spill_m']={str(d):spill(Z,(D<=d)&A) for d in (500,750,975)}
    a['all_grid_spill975_m']=spill(z[i-124:i+125,j-124:j+125],r[i-124:i+125,j-124:j+125]<=975)
    a['spill_excluding_gaps_m']=spill(np.where(A,Z,bot+200),D<=975)
    a['inner_anchor_gaps']=int(((D<=500)&~A).sum())
    a['native_to_bg_ratio']=a['spill_m']['975']/a['drop_m']
    domain=A&(D<=975)
    half=connected(domain&(Z<=.5*(bgz+bot)))
    # Directional contrast around floor, and sensitivity to background choice.
    a['ne_sw_medians_m']=[]
    for direction in [45,225,135,315]:
        m=A&(D>=96)&(D<=256)&(abs((bearing(X,Y)-direction+180)%360-180)<=30)
        a['ne_sw_medians_m'].append(np.median(Z[m]))
    a['axis_sensitivity']=[]
    for level in a['alt_bg_m']:
        region=connected(domain&(Z<=(level+bot)*.5))
        a['axis_sensitivity'].append(dict(**shape(region,X,Y),touches_limit=bool((region&~nd.binary_erosion(domain,structure)).any())))
    # Neighbor changes at 8 m. Test interpolated cells against bracketing 16 m anchors.
    errors=[]
    for d,e in [(1,0),(0,1),(1,1),(1,-1)]:
        def shift(v,k): return np.roll(v,(d*k,e*k),axis=(0,1))
        m=(r<=2*radius)&mb&~anchor&shift(anchor,1)&shift(anchor,-1)
        m &= (shift(fam,1)==fam)&(shift(fam,-1)==fam)
        errors.extend((z-.5*(shift(z,1)+shift(z,-1)))[m])
    a['upsample_signed_median_m']=np.median(errors)
    a['upsample_abs_errors_m']=quant(np.abs(errors))
    a['upsample_pairs']=len(errors)
    # Across-survey discontinuity after removing estimated flanking gradients.
    steps=[]
    for axis in (0,1):
        def mv(v,k):return np.roll(v,-k,axis)
        f=fam[cut]
        m=(D<=2*radius)&(mv(D,1)<=2*radius)&(f*mv(f,1)==2)&(mv(f,-1)==f)&(mv(f,2)==mv(f,1))
        m &= A&mv(A,1)&mv(A,2)&mv(A,-1)
        residual=(mv(Z,1)-Z)-.5*((Z-mv(Z,-1))+(mv(Z,2)-mv(Z,1)))
        steps.extend((residual*(mv(f,1)-f))[m])
    if steps: a['campaign_step_residual']=dict(n=len(steps),signed_median_m=np.median(steps),abs_m=quant(np.abs(steps)))
    a['half']=shape(half,X,Y)
    border=nd.binary_dilation(half,structure)&~half
    a['half']['perimeter_neighbor_counts']=counts(ids[cut][border])
    a['half']['touches_limit']=bool((half&~nd.binary_erosion(domain,structure)).any())
    a['half']['deficit_m3']=256*(bgz-Z[half]).sum()
    a['half']['high_u_fraction']=np.mean(u[cut][half]>5)
    a['half']['u_m']=quant(u[cut][half])
    a['half']['campaign_counts']=counts(ids[cut][half])
    a['spill_half']=shape(connected(domain&(Z<=bot+a['spill_m']['975']/2)),X,Y)
    a['spill_half']['deficit_m3']=256*(bot+a['spill_m']['975']-Z[connected(domain&(Z<=bot+a['spill_m']['975']/2))]).sum()
    # Slopes on a 32 m baseline in a 64 m belt around the half-depth footprint.
    belt=nd.binary_dilation(half,structure,4)&~nd.binary_erosion(half,structure,4)&nd.binary_erosion(A,structure)
    slope=np.degrees(np.arctan(np.hypot(*np.gradient(Z,16))))
    a['wall_slope_deg']=quant(slope[belt])
    a['wall_slope_by_quadrant_p90']=[np.percentile(slope[m],90) if m.any() else None for m in
        [belt&(((bearing(X,Y)+45)//90)%4==k) for k in range(4)]]
    # Broad highs. Filter over 5x5 grid, require multibeam throughout.
    smooth=nd.median_filter(z,size=5)
    good=nd.binary_erosion(mb,structure,2)
    near=(r<=500)&good
    peak=np.unravel_index(np.argmax(np.where(near,smooth,-np.inf)),z.shape)
    a['high']=dict(above_bg_m=smooth[peak]-bgz,range_m=r[peak],bearing_deg=bearing(x[peak],y[peak]),
        area_plus10_m2=int((near&(smooth>=bgz+10)).sum()*64),
        area_plus5_m2=int((near&(smooth>=bgz+5)).sum()*64))
    # Robust local plane as a sensitivity test for a sloping shelf.
    B=np.stack([x[bg],y[bg],np.ones(bg.sum())],axis=1)
    ok=np.ones(bg.sum(),bool)
    for _ in range(5):
        beta=np.linalg.lstsq(B[ok],z[bg][ok],rcond=None)[0]
        err=z[bg]-B@beta
        ok=abs(err)<max(2,3*np.median(abs(err)))
    resid=smooth-(beta[0]*x+beta[1]*y+beta[2])
    a['high']['area_plane_plus10_m2']=int((near&(resid>=10)).sum()*64)
    a['high'].update(above_plane_m=resid[near].max(),plane_drop_m=beta[2]-bot,
                     plane_deg=np.degrees(np.arctan(np.hypot(*beta[:2]))))
    # Positive, compact returns over a 112 m local median.
    local=Z-nd.median_filter(Z,7)
    nearfoot=nd.binary_dilation(half,structure,5)&nd.binary_erosion(A,structure,3)
    a['compact_high_m']=np.max(local[nearfoot])
    # Isolated peaks must stand above the surrounding ring in every direction.
    ring=(np.hypot(*np.mgrid[-4:5,-4:5])>=3)&(np.hypot(*np.mgrid[-4:5,-4:5])<=4)
    test=nd.binary_dilation(half,structure,5)&nd.binary_erosion(A,structure,4)
    prom=Z-nd.maximum_filter(Z,footprint=ring)
    loc=np.unravel_index(np.argmax(np.where(test,prom,-np.inf)),Z.shape)
    a['isolated_peak_m']=max(0,float(prom[loc]))
    a['peak_offset_e_n_z_m']=[X[loc],Y[loc],Z[loc]]
    # Separate all-product map from native-only half-depth contour.
    ax.imshow(np.where(mb,z-bgz,np.nan),extent=(x.min()-4,x.max()+4,y.min()-4,y.max()+4),
              cmap='RdYlBu_r',vmin=-35,vmax=35)
    ax.contour(x,y,np.where(mb,z-bgz,np.nan),levels=np.arange(-60,41,10),linewidths=.42,colors='#2a2933')
    ax.contour(X,Y,half,levels=[.5],colors='lime',linewidths=1.3)
    if (q&(r<965)).any() and (w&(r<965)).any():
        ax.contour(x,y,np.where(mb,fam,np.nan),levels=[1.5],colors='#ec14b1',linewidths=1)
    ax.plot(0,0,'w+',ms=10,mew=1.5)
    ax.set(xlim=(-960,960),ylim=(-960,960),xticks=[-800,0,800],yticks=[-800,0,800])
    ax.set_title(f"{code}    {bot:.1f} m   /   {bgz:.1f} m",fontsize=11)
    ax.set_facecolor('#cfcfcf')
    return a

def clean(v):
    if isinstance(v,dict): return {k:clean(n) for k,n in v.items()}
    if isinstance(v,list): return list(map(clean,v))
    if isinstance(v,(float,np.floating)): return round(float(v),8) if np.isfinite(v) else None
    if isinstance(v,np.integer): return int(v)
    return v

if __name__=='__main__':
    controls=[wfs(c,c) for c in K[:3]]
    for k,lat,lon,tile in [(0,27.28740,-83.16030,'BF2GX2KH'),(1,27.13712,-83.43993,'BC25Z26M'),
                           (2,28.429333,-82.709145,'BH4S457J')]:
        controls.append(wfs(dict(lat=lat,lon=lon,tile=tile),K[k]))
    fig,axes=plt.subplots(2,5,figsize=(17,7.8),layout='constrained')
    data=[audit(c,f'C{i+1}' if i<9 else 'MS',ax) for i,(c,ax) in enumerate(zip(C+[K[4]],axes.flat))]
    fig.suptitle('Floor / local background (m)     •     Grid north up, offsets in metres     •     Green = half relief     •     Magenta = survey boundary     •     Grey = other sources')
    fig.colorbar(axes.flat[0].images[0],ax=axes,orientation='horizontal',shrink=.55,aspect=55,pad=.035,
                 label='Elevation relative to 600–900 m median (m)   •   10 m contours')
    fig.savefig('figures/astra_morphology.png',dpi=160)
    fig2,ax=plt.subplots(figsize=(5,5),layout="constrained")
    scour=audit(dict(tile=C[0]['tile'],lat=other['19b'][0],lon=other['19b'][1]),'K19',ax)
    fig2.savefig('figures/astra_scour_control.png',dpi=140)
    # Independent square checks on the positive control and the other tile at original Amberjack.
    extra=[wfs(dict(K[0],tile='BF2GX2KH'),K[0]),wfs(K[4],K[4])]
    # Archive judgments separately from measured quantities. This screen is retrospective.
    why=[
        'Strong multibeam low with no substantial adjacent high. NE alignment and a small floor gap weaken the collapse claim.',
        'Deep asymmetric low extending into a curved trough. Local generalization affects the wall and the escarpment-scour analog matters.',
        'Steep and deep like Marathon, but tightly coupled to a southwest high. Either process could dominate.',
        'Compact and mostly closed without a large high. Strongly offset floor and uneven walls leave origin unresolved.',
        'Moderate closure, strongly unequal walls, low extending laterally and a compact positive return. No diagnostic collapse evidence.',
        'Broad elevated northwest flank and limited closure. The low persists in W00406 alone. Prefer flank scour. Using detrended area moves C6 to ambiguous.',
        'Southwest high and transverse depression favor scour, but substantial closure leaves a mixed origin viable.',
        'Open southward trough alongside a high ridge. The large nominal footprint is not an individual closed sink.',
        'Closed but shallow low next to a modest southwest rise. Weak slopes and modest relief are non-diagnostic.']
    assert len(C)==len(why) and all(x['matches'] for x in controls[:3])
    for i,a in enumerate(data[:-1]):
        high=a['high']
        reject=(high['area_plus10_m2']>=100000 and high['above_plane_m']>=10 and
                a['spill_excluding_gaps_m']/a['drop_m']<2/3)
        assert reject==(i in [5,7])
        a['verdict']='CURRENT_SCOUR_MOAT_KILLED' if reject else 'REAL_KARST_OR_SCOUR_AMBIGUOUS'
        a['reason']=why[i]
        a['detrended_area_verdict']=('CURRENT_SCOUR_MOAT_KILLED' if
            high['area_plane_plus10_m2']>=100000 and high['above_plane_m']>=10 and
            a['spill_excluding_gaps_m']/a['drop_m']<2/3 else 'REAL_KARST_OR_SCOUR_AMBIGUOUS')
        a['anthropogenic_peak_flag']=a['isolated_peak_m']>4
        a['prior_art']='No individual match established among checked sites. Novelty unverified.'
        a['anthropogenic']='Borrow and platform unlikely. Wreck scour unconfirmed and not excluded.'
        a['artifact']='Multibeam-supported low. '+({0:'Small GMRT and generalization patch.',1:'Small generalization patch.',5:'Cross-survey seam in flank.'}.get(i,'No source boundary in nominal footprint other than upsampling.'))
    for n,a in enumerate(controls):
        a['coordinate_source']='calibration_results.json' if n<3 else ('USGS' if n<5 else 'CaveAtlas')
    output=dict(VERDICT='NO_VERIFIED_UNCATALOGED_KARST',verdict_counts=dict(Counter(x['verdict'] for x in data[:-1])),
        calibration_verdict='Numerical null reproduced. Amberjack and Green Banana mislocated. Null persists at USGS sites, Amberjack uses H07793.',
        limitations=['C6 is sensitive to the area baseline. Only C8 is rejected with both baselines.',
            'The broad-high screen misses the K19 escarpment scour analogue. Ambiguity does not imply likely karst.',
            'A 16 m contributor cell is a gridded estimate. Local sharp steps and within-survey errors remain possible.',
            'No exhaustive wreck, well or geological inventory clearance. Peak flag is a 4 m follow-up screen only.'],
        scope='Local BlueTopo and RATs, named reference checks and literature. Origin and catalog completeness unproven.',
        methods=dict(report='astra_redteam_verdict.md',order='verified_karst_candidates.json, 1-based',
            spill_m='Escape to distance or adjacent missing anchor, keyed by metres',
            spill_excluding_gaps_m='Escape to 975 m with missing anchors blocked',
            quantiles='Uncertainty, slope, absolute steps and errors are median, p95, max. Elevation triples are min, median, max.',
            azimuth='Grid north clockwise. NE, SW, SE, NW for ne_sw_medians_m. N, E, S, W wall quadrants.',
            half='8-connected component on 16 m contributor grid at half background relief',
            sensitivity='400-600 and 800-1000 m background rings',
            screening='Reject as flank scour if at least 10 ha at +10 m, peak residual >=10 m and blocked-gap escape <2/3 of background relief. Retrospective, not genetic proof.'),
        sources=dict(Reed2005='https://sedarweb.org/docs/wsupp/S22_RD11_SinkholesKeys.pdf#page=6',
            Reed2013='https://nsuworks.nova.edu/occ_facarticles/110/',
            cruise='https://repository.library.noaa.gov/view/noaa/988/noaa_988_DS1.pdf',
            hapc='https://www.law.cornell.edu/cfr/text/50/622.224',
            USGS='https://cmgds.marine.usgs.gov/catalog/spcmsc/WFS_Radioisotope_Study.faq.html',
            BOEM='https://www.boem.gov/oil-gas-energy/atlantic-ocs-lease-status-information',
            NOAA_WFS='https://oceanexplorer.noaa.gov/expedition/20blue-holes/',
            W00424='https://www.ngdc.noaa.gov/nos/W00001-W02000/W00424.html',
            W00406='https://www.ngdc.noaa.gov/nos/W00001-W02000/W00406.html',
            H07793='https://www.ngdc.noaa.gov/nos/H06001-H08000/H07793.html',
            H08013='https://www.ngdc.noaa.gov/nos/H08001-H10000/H08013.html',
            Michael='https://www.fisheries.noaa.gov/inport/item/69338',
            CaveAtlas='https://www.caveatlas.com/systems/system.asp?ID=138&co=US'),
        extra_checks=extra,scour_control=scour,candidates=data[:-1],marathon=data[-1],calibration=controls,rat=rat,reference_latlon={**refs,**other})
    (R/'astra_redteam_verdict.json').write_text(json.dumps(clean(output),indent=2,allow_nan=False)+'\n')
