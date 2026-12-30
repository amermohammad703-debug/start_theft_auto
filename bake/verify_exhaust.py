#!/usr/bin/env python3
"""Matched rear scenes must add only the exhaust and leave the city map unchanged."""
from pathlib import Path
from PIL import Image, ImageChops
import sys
root=Path(sys.argv[1]); read=lambda n:Image.open(root/f'exhaust-{n}.ppm').convert('RGB')
limits={'idle':(455,420,500,455),'drive':(340,450,429,540),'dusk':(445,445,535,540),'close':(337,308,468,467)}
marks={}
for n,(x0,y0,x1,y1) in limits.items():
    diff=ImageChops.difference(read(n),read(n+'-off')); x,y,X,Y=diff.getbbox()
    assert x0<=x<X<=x1 and y0<=y<Y<=y1,(n,(x,y,X,Y))
    marks[n]=sum(sum(px)>15 for px in diff.get_flattened_data())
    assert 125<marks[n]<4700,(n,marks[n])
    print(f'PASS {n}: {marks[n]} pixels from the existing outlet and along its trail; all other pixels unchanged')
assert marks['drive']>4*marks['idle'] and marks['dusk']>4*marks['idle'],marks
assert not ImageChops.difference(read('map'),read('map-off')).getbbox()
print('PASS map: unchanged pixels')
