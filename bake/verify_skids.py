#!/usr/bin/env python3
"""Verify the marks darken only the expected roadway and fade without a HUD change."""
from pathlib import Path
from PIL import Image, ImageChops
import sys
root=Path(sys.argv[1]); read=lambda n:Image.open(root/f'skid-{n}.ppm').convert('RGB')
bounds={'brake':(176,418,518,540),'top':(385,208,727,520),'turn':(252,418,530,540),'turn-top':(377,200,706,390),'dusk':(377,200,706,390)}
def change(n,off):
    a,b=read(n),read(off);d=ImageChops.difference(a,b);assert not ImageChops.subtract(a,b).getbbox(),n
    return d.getbbox(),sum(sum(v) for v in d.get_flattened_data())
strength={}
for n,(x0,y0,x1,y1) in bounds.items():
    (x,y,X,Y),strength[n]=change(n,n+'-off')
    assert x0<=x<X<=x1 and y0<=y<Y<=y1 and strength[n]>35000,(n,(x,y,X,Y),strength[n])
    print(f'PASS {n}: localized darkening on road only, integrated RGB difference {strength[n]}')
_,fade=change('fade','top-off')
assert strength['top']*.25 < fade < strength['top']*.74,(strength['top'],fade)
assert change('gone','top-off')==(None,0)
assert change('map','map-off')==(None,0)
print(f"PASS fade: {fade/strength['top']:.0%} of fresh strength, then exact clear and unchanged full city map")
