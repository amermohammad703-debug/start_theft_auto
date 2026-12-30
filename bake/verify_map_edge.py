#!/usr/bin/env python3
import sys
from pathlib import Path
from PIL import Image, ImageChops
root=Path(sys.argv[1]); cases={'market':(None,0), 'cooper-inner':(None,0),
    'north-foot':((273,106,290,124),250), 'north-pin':((273,106,290,124),250),
    'radar':(None,0),'north-drive':((305,106,323,124),254),'off-chart':(None,0)}
for name,want in cases.items():
    with Image.open(root/f'map-edge-{name}-off.ppm') as off, Image.open(root/f'map-edge-{name}-on.ppm') as on:
        assert off.size==on.size==(960,540) and off.mode==on.mode=='RGB'
        diff=ImageChops.difference(off,on)
        got=diff.getbbox(),sum(rgb!=(0,0,0) for rgb in getattr(diff,'get_flattened_data',diff.getdata)())
        assert got==want,(name,got,want)
        if want[0]:
            region=on.crop(want[0]); data=list(getattr(region,'get_flattened_data',region.getdata)())
            assert sum(r<115 and g>190 and b>165 for r,g,b in data)>20
            assert sum(r>238 and g>220 and b>182 for r,g,b in data)>9
        print(f'PASS {name}: {got}')
