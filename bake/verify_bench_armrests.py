#!/usr/bin/env python3
import sys
from pathlib import Path
from PIL import Image, ImageChops
root=Path(sys.argv[1]); cases={'market':((244,239,721,292),2024), 'canal':((244,239,721,292),2025),
 'harbor-rain':((244,239,721,292),2024),'street':((416,254,556,280),229), 'back':(None,0), 'far':(None,0), 'simplified':(None,0), 'full-map':(None,0)}
for name,want in cases.items():
    with Image.open(root/f'bench-armrests-{name}-off.ppm') as off, Image.open(root/f'bench-armrests-{name}-on.ppm') as on:
        assert off.size==on.size==(960,540) and off.mode==on.mode=='RGB'
        diff=ImageChops.difference(off,on)
        got=diff.getbbox(),sum(rgb!=(0,0,0) for rgb in getattr(diff,'get_flattened_data',diff.getdata)())
        assert got==want,(name,got,want)
        print(f'PASS {name}: {got}')
