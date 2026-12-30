#!/usr/bin/env python3
"""Check occupied versus empty framebuffer readbacks at the same camera and car pose."""
from pathlib import Path
import sys
root=Path(sys.argv[1] if len(sys.argv)>1 else '.')
def get(name):
    with (root/f'librw-driver-{name}.ppm').open('rb') as f:
        assert f.readline()==b'P6\n' and f.readline()==b'960 540\n' and f.readline()==b'255\n'
        buf=f.read();assert len(buf)==960*540*3;return buf
empty,occupied=get('empty'),get('front')
for name in ('side','motion','exit'):assert get(name)!=occupied
head=(414,225,458,273)
def sample(rect):
    x,y,r,b=rect
    for row in range(y,b):
        for i in range((row*960+x)*3,(row*960+r)*3,3):
            yield max(abs(empty[i+j]-occupied[i+j]) for j in range(3))
assert sum(d>=9 for d in sample(head))>=120
assert max(sample((30,28,185,145)))==0
print('PASS matched occupied/empty frames: occupied windshield pixels change; exterior control pixels are unchanged.')
