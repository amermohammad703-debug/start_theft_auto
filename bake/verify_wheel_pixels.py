#!/usr/bin/env python3
"""Verifies pixel motion, excluding camera/car movement with a frozen same-pose control."""
from pathlib import Path
import sys
root=Path(sys.argv[1] if len(sys.argv)>1 else '.')
def load(name):
    with (root/f'wheels-{name}.ppm').open('rb') as f:
        assert f.readline()==b'P6\n' and f.readline().strip()==b'960 540' and f.readline()==b'255\n'
        rgb=f.read(); assert len(rgb)==960*540*3; return rgb

def changed(a,b,r):
    l,t,h,v=r
    return sum(max(abs(a[i+k]-b[i+k]) for k in range(3))>=5
               for y in range(t,v) for i in range((y*960+l)*3,(y*960+h)*3,3))

front=(377,316,438,396);rear=(704,251,738,303);control=(62,105,235,178)
a,b=load('left'),load('right'); c,d=load('forward'),load('frozen-control')
assert changed(a,b,front)>250 and changed(a,b,rear)<6 and changed(a,b,control)==0
assert changed(c,d,front)>180 and changed(c,d,rear)>30 and changed(c,d,control)==0
print('PASS wheel pixels: locks affect the front tire only; actual rolling phase changes both near rims against frozen control while facades stay fixed.')
