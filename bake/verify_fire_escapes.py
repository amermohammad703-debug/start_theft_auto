#!/usr/bin/env python3
"""Verify ironwork seats on baked masonry and changes only the selected facades."""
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
    points=[(u+side*edge+du,y+rise*k+h+dy) for side in (-1,1) for k in range(n) for h in (-.49,-.038) for du in (-.015,0,.015) for dy in (-.016,.016)]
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
    assert all(hits),(name,[p for p,h in zip(points,hits) if not h][:16]);print(f'PASS {name}: all {len(hits)} support and strut checks anchored in baked masonry.')
def image(tag):return Image.open(frames/f'escape-{tag}.ppm').convert('RGB')
def delta(a,b):
    im=ImageChops.difference(image(a),image(b));rect=im.getbbox()
    if rect is None:return rect,0
    v=im.crop(rect).tobytes();return rect,sum(bool(r|g|b) for r,g,b in zip(v[::3],v[1::3],v[2::3]))
regions={'market':(425,150,585,299),'south':(390,100,521,450),'foundry':(396,145,586,307),'far':(415,145,511,371),'rain':(425,150,585,299),'south-rain':(390,100,521,450)}
for tag,(x,y,w,h) in regions.items():
    b,n=delta(f'{tag}-off',f'{tag}-on');assert b and x<=b[0]<b[2]<=w and y<=b[1]<b[3]<=h and n>500,(tag,b,n)
    print(f'PASS {tag}: {n} pixels changed only in the selected facade ({b}).')
for tag in ('map','remote'):
    assert delta(f'{tag}-off',f'{tag}-on')==(None,0);print(f'PASS {tag}: pixel-identical.')
b,n=delta('rain-on','simplified');assert b and 430<b[0]<b[2]<576 and 157<b[1]<b[3]<294 and 100<n<4000,(b,n)
print(f'PASS the simplified mesh keeps the stair outline with small detail changes within the local envelope ({n} pixels).')
if (frames/'escape-bench-on.ppm').exists():
    b,n=delta('bench-on','bench-off');assert b and n>600,(b,n)
    print(f'PASS chase benchmark visibly renders the new ironwork ({n} pixels).')
