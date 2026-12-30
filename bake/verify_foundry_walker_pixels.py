#!/usr/bin/env python3
"""Confirm the new Foundry wardrobe changes stride at exactly the same world position."""
from pathlib import Path
import sys
p = Path(sys.argv[1])
def read(n):
    tag, size, scale, body = (p / f'foundry-match-{n}.ppm').read_bytes().split(b'\n', 3)
    assert (tag,size,scale,len(body)) == (b'P6',b'960 540',b'255',960*540*3)
    return body
one,two = read('a'),read('b')
def changed(x0,y0,x1,y1):
    return sum(one[i:i+3]!=two[i:i+3] for y in range(y0,y1) for i in range((y*960+x0)*3,(y*960+x1)*3,3))
body=changed(415,175,550,394); legs=changed(415,276,550,394); control=changed(183,54,350,184)
assert body>1200 and legs>550 and control==0,(body,legs,control)
print(f'PASS Foundry matched animation: {body} changed body pixels, {legs} around the legs, zero in the storefront control.')
