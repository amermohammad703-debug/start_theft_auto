#!/usr/bin/env python3
"""Confirm the chimney footings intersect the actual baked roof surfaces."""
from math import cos,sin,tau
from pathlib import Path
from re import findall
from struct import unpack_from
from sys import argv
root=Path(argv[1]); mesh=(root/'assets/world/foundry_east.rwg').read_bytes()
header=(root/'src/chimney_smoke.hpp').read_text().split('stacks',1)[1].split(';',1)[0]
anchors=[tuple(float(v) for v in match) for match in findall(r'\{([\d.]+)f,([\d.]+)f,([\d.]+)f\},([\d.]+)f,([\d.]+)f',header)]
assert len(anchors)==2
points=[[(x,z)]+[(x+radius*1.28*cos(tau*k/8),z+radius*1.28*sin(tau*k/8)) for k in range(8)] for x,y,z,height,radius in anchors]
levels=[[[] for p in stack] for stack in points]
magic,batches=unpack_from('<II',mesh); assert magic==0x32574752
pos=8
for _ in range(batches):
    _,n=unpack_from('<II',mesh,pos);pos+=8
    for k in range(0,n,3):
        (x,y,z),(a,b,c),(d,e,f)=(unpack_from('<3f',mesh,pos+(k+j)*48) for j in range(3))
        den=(c-f)*(x-d)+(d-a)*(z-f)
        if abs(den)<1e-7:continue
        bounds=(min(x,a,d),max(x,a,d),min(z,c,f),max(z,c,f))
        for p,hits in zip(points,levels):
            for (s,t),heights in zip(p,hits):
                if not(bounds[0]-1e-6<=s<=bounds[1]+1e-6 and bounds[2]-1e-6<=t<=bounds[3]+1e-6):continue
                u=((c-f)*(s-d)+(d-a)*(t-f))/den;v=((f-z)*(s-d)+(x-d)*(t-f))/den
                if min(u,v,1-u-v)>-1e-5:heights.append(y*u+b*v+e*(1-u-v))
    pos+=n*48
assert pos==len(mesh)
for (x,y,z,_,_),stack in zip(anchors,levels):
    roof=[max(s) for s in stack];assert all(.006<h-y<.016 for h in roof),(x,y,z,roof)
    print(f'PASS stack at {x}, {z}: base at {y} m fits roof at {roof[0]:.3f} m, nine footprint samples')
