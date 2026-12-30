#!/usr/bin/env python3
"""Check matched in-game renders: the walker changes, a separated building patch does not."""
import sys
from pathlib import Path
root=Path(sys.argv[1] if len(sys.argv)>1 else '.')
def payload(name):
    f=(root/f'walker-match-{name}.ppm').read_bytes()
    tag,dims,scale,data=f.split(b'\n',3)
    assert tag==b'P6' and dims==b'960 540' and scale==b'255' and len(data)==960*540*3
    return data
a,b=payload('a'),payload('b')
def changed(rect):
    x0,y0,x1,y1=rect
    return sum(a[i:i+3]!=b[i:i+3] for y in range(y0,y1) for x in range(x0,x1) for i in [(y*960+x)*3])
body=changed((355,252,520,412));outside=changed((635,48,840,210))
assert body>900 and outside==0,(body,outside)
print(f'PASS rendered walker changes stride silhouette ({body} pixels); distant building control identical.')
