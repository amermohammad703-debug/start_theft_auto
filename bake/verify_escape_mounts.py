#!/usr/bin/env python3
"""Verify plate seating on baked masonry and matched fire escape frames."""
import re
from pathlib import Path
from sys import argv
from struct import unpack_from
from PIL import Image, ImageChops
src,frames=map(Path,argv[1:3]); header=(src/'src/fire_escapes.hpp').read_text();body=header.split('escapes{{',1)[1].split('}};',1)[0]; feet=[(*map(float,m[:6]),int(m[6]),m[7]=='true') for m in re.findall(r'\{([\d.-]+)f,([\d.-]+)f,([\d.-]+)f\},([\d.]+)f,([\d.]+)f,([\d.]+)f,(\d+),(true|false)',body)]
assert len(feet)==3
insets=list(map(float,re.search(r'bracketInset[^;]*?alongX\?([.\d]+)f:([.\d]+)f',header).groups()))
for (x,y,z,rise,span,depth,n,alongx),name,brick in zip(feet,('north_market','market_open','foundry_street'),(31,0,51)):
    axis,along,face=(2,0,+1) if alongx else (0,2,-1);origin=(x,y,z); mount=origin[axis]; u=origin[along]; edge=span/2-insets[0 if alongx else 1]
    points=[(u+side*edge+du,y+rise*k+h+dy) for side in (-1,1) for k in range(n) for h in (-.49,-.038) for du in (-.091,0,.091) for dy in (-.102,0,.102)]
    mesh=(src/f'assets/world/{name}.rwg').read_bytes();magic,nb=unpack_from('<II',mesh);assert magic==0x32574752
    p=8; hits=[[] for _ in points]
    for _ in range(nb):
        tex,count=unpack_from('<II',mesh,p);p+=8
        if tex==brick:
            for j in range(0,count,3):
                ps=[unpack_from('<12f',mesh,p+(j+k)*48) for k in range(3)]
                if not all(v[8+axis]*face>.90 and .002<face*(v[axis]-mount)<.061 and int(v[-1])==(9 if alongx else 3) for v in ps):continue
                (a,b),(c,d),(e,f)=[(v[along],v[1]) for v in ps]
                den=(d-f)*(a-e)+(e-c)*(b-f)
                if abs(den)<1e-7:continue
                for (s,t),out in zip(points,hits):
                    w=((d-f)*(s-e)+(e-c)*(t-f))/den;v=((f-b)*(s-e)+(a-e)*(t-f))/den
                    if min(w,v,1-w-v)>-1e-5:out.append(face*(ps[0][axis]-mount))
        p+=count*48
    assert p==len(mesh)
    assert all(hits),(name,[p for p,h in zip(points,hits) if not h][:16]);print(f'PASS {name}: all {len(hits)} plate seating samples backed by baked masonry.')
prefix = 'escape-mounts-'
expected = {
    'market': ((319, 178, 609, 400), 901),
    'street': ((440, 214, 533, 299), 231),
    'harbor-rain': ((267, 11, 648, 531), 1351),
    'foundry-rain': ((319, 178, 610, 400), 892),
    **dict.fromkeys(('far', 'remote', 'simplified', 'full-map'), (None, 0)),
}
assert {p.name for p in frames.glob('*.ppm')} == {f'{prefix}{tag}-{mode}.ppm' for tag in expected for mode in ('off', 'on')}
for tag, pattern in expected.items():
    a, b = (Image.open(frames / f'{prefix}{tag}-{mode}.ppm').convert('RGB') for mode in ('off', 'on'))
    assert a.size == b.size == (960,540)
    delta = ImageChops.difference(a,b); box = delta.getbbox(); raw = delta.crop(box).tobytes() if box else b''
    n = sum(bool(r | g | b) for r,g,b in zip(raw[::3],raw[1::3],raw[2::3]))
    assert (box,n) == pattern, (tag,box,n,pattern)
    print(f'PASS {tag}: {n} changed pixels, bounds {box}')
