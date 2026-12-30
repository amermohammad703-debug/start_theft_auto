#!/usr/bin/env python3
"""Validate the exact illuminated lenses in matching camera and weather states."""
from pathlib import Path
from PIL import Image, ImageChops
import sys
root=Path(sys.argv[1]); load=lambda name: Image.open(root/f'utility-{name}.ppm').convert('RGB')
fields={'reverse-day':(2,0),'reverse-rain':(2,0),'all-rain':(2,2),'hazard-front':(0,2),'hazard-rear':(0,2)}
for view,(whites,ambers) in fields.items():
    live,off=load(view),load(view+'-off'); bounds=ImageChops.difference(live,off).getbbox()
    assert bounds and 400<=bounds[0]<bounds[2]<=560 and 240<=bounds[1]<bounds[3]<=285,(view,bounds)
    white=[0,0]; amber=[0,0]
    for y in range(240,285):
        for x in range(400,560):
            r,g,b=live.getpixel((x,y)); r0,g0,b0=off.getpixel((x,y)); side=int(x>=480)
            if r>185 and b>175 and max(r,g,b)-min(r,g,b)<45 and b-b0>60: white[side]+=1
            if r>170 and .30*r<g<.86*r and r-g>25 and g-b>35 and r-r0>40: amber[side]+=1
    assert (min(white)>=22 if whites else sum(white)==0),(view,white)
    assert (min(amber)>=40 if ambers else sum(amber)==0),(view,amber)
    print(f'PASS {view}: white left/right {white}, amber left/right {amber}; all changed pixels remain within lenses')
assert not ImageChops.difference(load('hazard-dark'),load('hazard-rear-off')).getbbox()
print('PASS both hazard sides return to the same dark phase, pixel-identical to disabled')
