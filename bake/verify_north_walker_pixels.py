#!/usr/bin/env python3
"""Two poses of the new sidewalk walker at the same position and camera."""
import sys
from pathlib import Path
root=Path(sys.argv[1])
def read(name):
    tag,dims,scale,buf=(root/f'north-life-stride-{name}.ppm').read_bytes().split(b'\n',3)
    assert (tag,dims,scale,len(buf))==(b'P6',b'960 540',b'255',960*540*3)
    return buf
one,two=read('a'),read('b')
def changed(x0,y0,x1,y1):
    return sum(one[i:i+3]!=two[i:i+3] for y in range(y0,y1) for i in range((y*960+x0)*3,(y*960+x1)*3,3))
body=changed(522,166,665,406)
stride=changed(525,286,667,420)
control=changed(770,90,925,235)
assert body>1200 and stride>550 and control==0,(body,stride,control)
print(f'PASS North walker matched pose: {body} body pixels and {stride} stride pixels changed; wall control unchanged.')
