#!/usr/bin/env python3
"""Check prop contact with the baked ground and deterministic sidewalk captures."""
import re
from pathlib import Path
from struct import unpack_from
from sys import argv
from PIL import Image, ImageChops

source,frames=map(Path,argv[1:3]); header=(source/'src/sidewalk_props.hpp').read_text()
props=[(k,float(x),float(z),int(face),float(lift or 0)) for k,x,z,face,lift in re.findall(r'\{Kind::(bench|hydrant|paper),(-?[\d.]+)f,(-?[\d.]+)f,(-?1),\{[^}]+\}(?:,([\d.]+)f)?\}',header)]
assert len(props)==7
samples=[]
for kind,x,z,face,lift in props:
    floor=(.009 if z < -79 else .088)+lift
    if kind=='bench':
        local=[(side*.71+a,depth+b) for side in (-1,1) for depth in (-.215,.184) for a in (-.04,0,.04) for b in (-.04,0,.04)]
    else:
        local=[(a,b) for a in (-.09,0,.09) for b in (-.09,0,.09)]
    samples.append([(x+face*b,z-face*a,floor,[]) for a,b in local])
flat=[s for group in samples for s in group]
for section in ('market_open','north_market','south_loading','harbor_walkway'):
    mesh=(source/f'assets/world/{section}.rwg').read_bytes(); magic,nb=unpack_from('<II',mesh); assert magic==0x32574752
    off=8
    for _ in range(nb):
        _,n=unpack_from('<II',mesh,off); off+=8
        for k in range(0,n,3):
            (x,y,z),(a,b,c),(d,e,f)=[unpack_from('<3f',mesh,off+(k+i)*48) for i in range(3)]
            if min(y,b,e)>.20 or max(y,b,e)<-.1:continue
            den=(c-f)*(x-d)+(d-a)*(z-f)
            if abs(den)<1e-7:continue
            xmin,xmax=sorted((min(x,a,d),max(x,a,d))); zmin,zmax=sorted((min(z,c,f),max(z,c,f)))
            for s,t,floor,out in flat:
                if not xmin-.00001<=s<=xmax+.00001 or not zmin-.00001<=t<=zmax+.00001:continue
                u=((c-f)*(s-d)+(d-a)*(t-f))/den; v=((f-z)*(s-d)+(x-d)*(t-f))/den
                if min(u,v,1-u-v)>-1e-5:out.append(y*u+b*v+e*(1-u-v))
        off+=n*48
    assert off==len(mesh)
for (kind,x,z,_,_),group in zip(props,samples):
    residual=[max(ys,default=-10)-(floor-.004) for _,_,floor,ys in group]
    assert all(-.012<=r<=.035 for r in residual),(kind,x,z,min(residual),max(residual))
    print(f'PASS {kind} at ({x}, {z}): {len(group)} baked contacts, {min(residual)*1000:.1f} to {max(residual)*1000:.1f} mm above model base.')

def delta(left,right):
    with Image.open(frames/f'prop-{left}.ppm') as a, Image.open(frames/f'prop-{right}.ppm') as b:
        d=ImageChops.difference(a,b)
    r,g,b=d.split(); return ImageChops.lighter(ImageChops.lighter(r,g),b).point(lambda p: int(bool(p)))
def count(im):return im.histogram()[1]
def within(d,region):
    x,y,X,Y=d.getbbox(); l,t,r,b=region
    return l<=x<X<=r and t<=y<Y<=b
market=[(345,255,399,320),(379,343,429,417),(489,241,557,288)]
harbor=[(193,258,245,321),(599,227,746,306)]
canal=[(218,260,382,355),(582,234,641,310)]
for key,rect,items,minimum in [('market',(345,195,905,417),market,2500),('rain',(345,195,905,417),market,2500),('canal',(218,236,641,354),canal,5000),('harbor',(193,225,746,321),harbor,3500),('harbor-rain',(193,225,746,321),harbor,3500),('far',(273,253,510,282),[],75)]:
    d=delta(key+'-on',key+'-off'); n=count(d)
    assert n>=minimum and within(d,rect),(key,n,d.getbbox())
    for item in items: assert count(d.crop(item))>160,(key,item)
    print(f'PASS {key}: {n} pixels changed within {d.getbbox()}, all intended near props individually visible.')
for key in ('map','remote'):
    assert count(delta(key+'-off',key+'-on'))==0,key
    print(f'PASS {key}: pixel-identical.')
d=delta('rain-on','simplified'); n=count(d)
assert 600<n<2600 and within(d,(360,240,558,417)),(n,d.getbbox())
print(f'PASS detail switch: {n} pixels changed only inside the near prop area.')
if len(argv)>3:
    frames=Path(argv[3]); d=delta('bench-on','bench-off')
    assert count(d)>1400 and within(d,(207,200,874,310)),(count(d),d.getbbox())
    print(f'PASS ordinary chase benchmark: {count(d)} visible prop pixels in {d.getbbox()}.')
