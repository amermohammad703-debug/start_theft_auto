#!/usr/bin/env python3
import sys
from pathlib import Path
from PIL import Image, ImageChops
root=Path(sys.argv[1]); cases={'market':((396,317,564,362),6848),'canal-rain':((396,317,564,362),6848),'street':((464,288,496,309),377),'side':(None,0),'far':(None,0),'simplified':(None,0),'full-map':(None,0)}
for name,want in cases.items():
    with Image.open(root/f'paper-coin-{name}-off.ppm') as off, Image.open(root/f'paper-coin-{name}-on.ppm') as on:
        assert off.size==on.size==(960,540) and off.mode==on.mode=='RGB'
        diff=ImageChops.difference(off,on)
        got=diff.getbbox(),sum(rgb!=(0,0,0) for rgb in getattr(diff,'get_flattened_data',diff.getdata)())
        assert got==want,(name,got,want)
        print(f'PASS {name}: {got}')
