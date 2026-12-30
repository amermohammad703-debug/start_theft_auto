#!/usr/bin/env python3
"""Verify baked roof seats and the matched daytime, rain, distance and map captures."""
import re
from pathlib import Path
from struct import unpack_from
from sys import argv
from PIL import Image, ImageChops
src,frames=(Path(v) for v in argv[1:3])
header=(src/'src/roof_tanks.hpp').read_text().split('tanks{{',1)[1].split('}};',1)[0]
anchors=[tuple(map(float,v)) for v in re.findall(r'\{(-?[\d.]+)f,(-?[\d.]+)f,(-?[\d.]+)f\},([\d.]+)f',header)]
assert len(anchors)==3
foot=float(re.search(r'footing=([\d.]+)f',(src/'src/roof_tanks.hpp').read_text())[1])
for (cx,cy,cz,r),file in zip(anchors,('north_market','market_open','foundry_east')):
    mesh=(src/f'assets/world/{file}.rwg').read_bytes();magic,nb=unpack_from('<II',mesh); assert magic==0x32574752
    # Nine samples per pad plus the center of the tank.
    points=[(cx,cz)]+[(cx+sx*r*foot+u,cz+sz*r*foot+v) for sx in (-1,1) for sz in (-1,1) for u in (-.14,0,.14) for v in (-.14,0,.14)]
    hits=[[] for _ in points]; p=8
    for _ in range(nb):
        _,n=unpack_from('<II',mesh,p);p+=8
        for k in range(0,n,3):
            (x,y,z),(a,b,c),(d,e,f)=[unpack_from('<3f',mesh,p+(k+i)*48) for i in range(3)]
            if max(y,b,e)<cy-.02 or min(x,a,d)>cx+r or max(x,a,d)<cx-r or min(z,c,f)>cz+r or max(z,c,f)<cz-r:continue
            den=(c-f)*(x-d)+(d-a)*(z-f)
            if abs(den)<1e-7:continue
            for (s,t),out in zip(points,hits):
                u=((c-f)*(s-d)+(d-a)*(t-f))/den;v=((f-z)*(s-d)+(x-d)*(t-f))/den
                if min(u,v,1-u-v)>-1e-5:out.append(y*u+b*v+e*(1-u-v))
        p+=n*48
    assert p==len(mesh)
    assert all(h and .006<max(h)-cy<.016 for h in hits),(file,cy,[max(h,default=0) for h in hits])
    print(f'PASS {file}: four separate pads and tank center seated in actual roof at {max(hits[0]):.3f} m ({len(hits)} samples).')
def img(tag):return Image.open(frames/f'towers-{tag}.ppm').convert('RGB')
def diff(a,b):
    im=ImageChops.difference(img(a),img(b)); bounds=im.getbbox()
    if not bounds:return None,0
    raw=im.crop(bounds).tobytes()
    return bounds,sum(bool(r|g|b) for r,g,b in zip(raw[::3],raw[1::3],raw[2::3]))
for tag,limits in dict(market=(430,155,540,280),harbor=(460,130,550,237),east=(400,145,550,247),far=(405,205,510,283),rain=(430,155,540,280),**{'east-rain':(400,145,550,247)}).items():
    b,n=diff(f'{tag}-off',f'{tag}-on');assert b and limits[0]<=b[0]<b[2]<=limits[2] and limits[1]<=b[1]<b[3]<=limits[3] and n>99,(tag,b,n)
    print(f'PASS {tag}: {n} changed pixels confined to the tank ({b}).')
for tag in ('map','remote'):
    assert not diff(f'{tag}-off',f'{tag}-on')[0]; print(f'PASS {tag}: exact matched frame.')
b,n=diff('rain-on','silhouette'); assert b and 20<n<1250 and 443<b[0]<b[2]<514 and 184<b[1]<b[3]<265,(b,n)
print(f'PASS same-camera detail and silhouette: only {n} pixels differ inside the tank area.')
if (frames/'towers-bench-on.ppm').exists():
    b,n=diff('bench-on','bench-off'); assert b and n>99,(b,n)
    print(f'PASS matched benchmark: {n} tower pixels in the ordinary chase camera ({b}).')
