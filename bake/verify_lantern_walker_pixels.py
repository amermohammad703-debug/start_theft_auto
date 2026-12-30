#!/usr/bin/env python3
"""Compare grounded gait poses at the same world position, angles and time."""
import sys
from pathlib import Path
root = Path(sys.argv[1])
def read(frame):
    tag,dims,scale,body=(root/f'life-match-{frame}.ppm').read_bytes().split(b'\n',3)
    assert (tag,dims,scale,len(body))==(b'P6',b'960 540',b'255',960*540*3)
    return body
one,two=read('a'),read('b')
def changed(x0,y0,x1,y1):
    return sum(one[i:i+3]!=two[i:i+3] for y in range(y0,y1) for i in range((y*960+x0)*3,(y*960+x1)*3,3))
body=changed(410,168,546,389)
legs=changed(410,275,546,389)
wall=changed(181,59,360,210)
assert body>1200 and legs>550 and wall==0,(body,legs,wall)
print(f'PASS Lantern Lane overlapping poses: {body} changed body pixels, {legs} in the lower body; unchanged storefront control.')
