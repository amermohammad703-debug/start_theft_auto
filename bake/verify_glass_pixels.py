#!/usr/bin/env python3
"""Run after MARKET_GLASS_PROOF=1 --test; checks the actual OpenGL color readback."""
from pathlib import Path
import sys

loc=Path(sys.argv[1] if len(sys.argv)>1 else '.')
def get(name):
    img=loc/f'librw-glass-{name}.ppm'
    with img.open('rb') as f:
        assert f.readline().strip()==b'P6'
        w,h=map(int,f.readline().split());assert (w,h)==(960,540) and f.readline().strip()==b'255'
        data=f.read();assert len(data)==w*h*3
    return data

def delta(a,b,rect):
    x,y,r,d=rect
    return [sum(abs(a[i+j]-b[i+j]) for j in range(3))/3 for y0 in range(y,d) for i in range((y0*960+x)*3,(y0*960+r)*3,3)]

def mean(vals): return sum(vals)/len(vals)

def number(vals,n): return sum(v>=n for v in vals)
opaque,reflective,plain,open_glass=(get(n) for n in ('before','front','noreflection-private','open-private'))
pane=(465,241,590,305); stable=(40,40,160,140)
old=delta(opaque,open_glass,pane);trans=delta(plain,open_glass,pane);gloss=delta(reflective,plain,pane)
assert mean(old)>15 and mean(trans)<mean(old)*.35, 'disabling reflections did not preserve the cabin view'
assert number(gloss,6)>1000 and mean(gloss)>6, 'gloss did not change enough pixels on the pane'
assert number(delta(reflective,open_glass,pane),5)>1000, 'glass pass accidentally omitted'
assert max(delta(reflective,plain,stable))==0, 'reflection leaked out of its material'
print(f'PASS all four matched OpenGL renders: cabin transmission (mean {mean(trans):.2f}/255 from open view vs {mean(old):.2f}/255 for opaque), reflected gloss (mean {mean(gloss):.2f}/255 change inside windshield), no difference in exterior control patch')
