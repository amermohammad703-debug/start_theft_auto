#!/usr/bin/env python3
import sys
from pathlib import Path
from PIL import Image, ImageChops
root=Path(sys.argv[1]); cases={'market':((414,166,559,270),1136),'street':((482,196,484,222),52),
 'harbor-rain':((484,138,494,239),1010),'east-rain':((465,140,475,263),1230),
 'far':(None,0),'simplified':(None,0),'east-unloaded':(None,0),'full-map':(None,0)}
for name,want in cases.items():
    with Image.open(root/f'tank-seams-{name}-off.ppm') as off, Image.open(root/f'tank-seams-{name}-on.ppm') as on:
        assert off.size==on.size==(960,540) and off.mode==on.mode=='RGB'
        diff=ImageChops.difference(off,on)
        got=diff.getbbox(),sum(rgb!=(0,0,0) for rgb in getattr(diff,'get_flattened_data',diff.getdata)())
        assert got==want,(name,got,want)
        print(f'PASS {name}: {got}')
