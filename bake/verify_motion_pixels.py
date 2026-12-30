#!/usr/bin/env python3
"""Verify rendered pose changes while same-camera background stays fixed."""
from pathlib import Path
import sys
root=Path(sys.argv[1] if len(sys.argv)>1 else '.')
def get(name):
    b=(root/f'proof-{name}.ppm').read_bytes(); assert b.startswith(b'P6\n960 540\n255\n');return b[15:]
def changed(a,b,rect):
    x,y,r,t=rect
    return sum(max(abs(a[i+j]-b[i+j]) for j in range(3))>=9 for row in range(y,t) for i in range((row*960+x)*3,(row*960+r)*3,3))
l,c,r=map(get,('steer-left','steer-center','steer-right'))
for a,b in [(l,c),(r,c),(l,r)]:
    assert changed(a,b,(402,213,560,375))>=660
    assert changed(a,b,(30,20,165,88))==0
reach,door,slide=map(get,('board-reach','board-open','board-slide'))
assert changed(reach,door,(303,201,610,530))>12000
assert changed(door,slide,(374,200,564,530))>4000
assert changed(door,slide,(40,30,245,130))==0
print('PASS matched rendered board/steering sequences: hand/rim and door/actor regions move; fixed exterior patches do not.')
