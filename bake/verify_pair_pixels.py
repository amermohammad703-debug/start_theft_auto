#!/usr/bin/env python3
"""Check matched in-game renders: both walkers change, a separated building patch does not."""
import sys
from pathlib import Path
root=Path(sys.argv[1] if len(sys.argv)>1 else '.')
def payload(name):
    f=(root/f'pair-poses-{name}.ppm').read_bytes()
    tag,dims,scale,data=f.split(b'\n',3)
    assert tag==b'P6' and dims==b'960 540' and scale==b'255' and len(data)==960*540*3
    return data
a,b=payload('a'),payload('b')
def changed(rect):
    x0,y0,x1,y1=rect
    return sum(a[i:i+3]!=b[i:i+3] for y in range(y0,y1) for x in range(x0,x1) for i in [(y*960+x)*3])
near=changed((377,222,445,357))
far=changed((447,174,516,287))
outside=changed((770,24,854,141))
assert near>900 and far>700 and outside==0,(near,far,outside)
print(f'PASS matched rendered walkers change stride ({near} near, {far} far pixels); distant storefront control identical.')
