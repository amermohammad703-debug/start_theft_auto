#!/usr/bin/env python3
"""Check matched in-game renders: the west walker changes pose, a separated building patch does not."""
import sys
from pathlib import Path
root=Path(sys.argv[1] if len(sys.argv)>1 else '.')
def payload(name):
    f=(root/f'west-walker-matched-{name}.ppm').read_bytes()
    tag,dims,scale,data=f.split(b'\n',3)
    assert tag==b'P6' and dims==b'960 540' and scale==b'255' and len(data)==960*540*3
    return data
a,b=payload('a'),payload('b')
def changed(rect):
    x0,y0,x1,y1=rect
    return sum(a[i:i+3]!=b[i:i+3] for y in range(y0,y1) for x in range(x0,x1) for i in [(y*960+x)*3])
near=changed((481,161,566,387))
far=changed((488,298,622,389))
outside=changed((667,138,829,231))
assert near>900 and far>700 and outside==0,(near,far,outside)
print(f'PASS west pedestrian changes pose at one fixed position ({near} body, {far} stride pixels); distant storefront control identical.')
