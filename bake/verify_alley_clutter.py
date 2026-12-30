#!/usr/bin/env python3
"""Check actual paved contacts and matched clutter captures."""
from pathlib import Path
from struct import unpack_from
from sys import argv
import re
from PIL import Image, ImageChops

source,frames=map(Path,argv[1:3]); header=(source/'src/alley_clutter.hpp').read_text()
sites=[(k,float(x),float(z),float(y),int(turn)) for k,x,z,y,turn in re.findall(r'\{Kind::(dumpster|crate|cardboard),(-?[\d.]+)f,(-?[\d.]+)f,([\d.]+)f,([01]),\{',header)]
assert len(sites)==6
start=[]
for kind,x,z,sea,turn in sites:
    if kind=='dumpster':
        probes=[(u+a,v+b) for u in (-.65,.65) for v in (-.29,.29) for a in (-.025,0,.025) for b in (-.031,0,.031)]
    elif kind=='crate':
        probes=[(a,b) for a in (-.40,-.2,0,.2,.40) for b in (-.30,-.15,0,.15,.30)]
    else:
        probes=[(u+a,z0+b) for u,z0,w,d in [(-.18,-.018,.22,.29),(.233,.053,.17,.21)] for a in (-w,0,w) for b in (-d,0,d)]
    start.append([(x+(b if turn else a),z+(-a if turn else b),sea,[]) for a,b in probes])
points=[p for g in start for p in g]
for tag in ('market_open','north_market','south_loading','harbor_walkway','dock_link'):
    mesh=(source/f'assets/world/{tag}.rwg').read_bytes(); magic,nb=unpack_from('<II',mesh); assert magic==0x32574752
    off=8
    for _ in range(nb):
        _,n=unpack_from('<II',mesh,off); off+=8
        for k in range(0,n,3):
            (x,y,z),(a,b,c),(d,e,f)=[unpack_from('<3f',mesh,off+(k+i)*48) for i in range(3)]
            if min(y,b,e)>.19 or max(y,b,e)<-.09:continue
            den=(c-f)*(x-d)+(d-a)*(z-f)
            if abs(den)<1e-7:continue
            left,right=min(x,a,d)-1e-5,max(x,a,d)+1e-5; south,north=min(z,c,f)-1e-5,max(z,c,f)+1e-5
            for s,t,sea,hits in points:
                if not (left<=s<=right and south<=t<=north):continue
                u=((c-f)*(s-d)+(d-a)*(t-f))/den; v=((f-z)*(s-d)+(x-d)*(t-f))/den
                if min(u,v,1-u-v)>-1e-5:hits.append(y*u+b*v+e*(1-u-v))
        off+=48*n
    assert off==len(mesh)
for (kind,x,z,_,_),group in zip(sites,start):
    gaps=[max(hits,default=-10)-(sea-.004) for _,_,sea,hits in group]
    assert min(gaps)>=-.011 and max(gaps)<=.023,(kind,x,z,min(gaps),max(gaps))
    print(f'PASS baked ground under {kind} at ({x}, {z}): {len(gaps)} ground samples, {min(gaps)*1000:.1f} to {max(gaps)*1000:.1f} mm above base.')

def delta(a,b):
    with Image.open(frames/f'alley-{a}.ppm') as A,Image.open(frames/f'alley-{b}.ppm') as B:
        r,g,b=ImageChops.difference(A,B).split()
    return ImageChops.lighter(ImageChops.lighter(r,g),b).point(lambda n:int(bool(n)))
def count(im):return im.histogram()[1]
market=[((350,195,430,343),1300),((430,195,637,343),9000)]
yard=[((428,202,637,350),13000)]
dock=[((205,228,308,312),1700),((528,249,602,321),1150),((628,233,717,322),2400),((0,164,72,210),50)]
for tag,areas in [('market',market),('yard',yard),('dock',dock),('rain',market),('yard-rain',yard),('far',[((267,243,427,285),100)])]:
    im=delta(tag+'-on',tag+'-off'); n=count(im)
    assert n==sum(count(im.crop(box)) for box,_ in areas),(tag,im.getbbox(),n,[(rect,count(im.crop(rect))) for rect,_ in areas])
    assert all(count(im.crop(rect))>=min_n for rect,min_n in areas),(tag,im.getbbox(),n)
    print(f'PASS {tag}: {n} changed pixels, all confined to the expected prop regions.')
for tag in ('map','remote'):
    assert not count(delta(tag+'-on',tag+'-off')),tag
    print(f'PASS {tag}: pixel-identical.')
im=delta('rain-on','simplified'); n=count(im)
assert 500<n<4000 and count(im.crop((435,195,624,340)))==n,(n,im.getbbox())
print(f'PASS detail switch: {n} changed pixels isolated to the Market dumpster and boxes.')
if len(argv)>3:
    frames=Path(argv[3]);im=delta('bench-on','bench-off');n=count(im); assert n>=850,n
    print(f'PASS benchmark contains {n} visible clutter pixels in ordinary chase.')
