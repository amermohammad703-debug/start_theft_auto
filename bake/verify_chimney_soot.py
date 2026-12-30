#!/usr/bin/env python3
import sys
from pathlib import Path
from PIL import Image, ImageChops
root=Path(sys.argv[1]); cases={'foundry-day':((427,240,535,298),5554), 'workshop-rain':((432,240,530,297),4944),
 'street':((159,339,180,349),153), 'map':(None,0), 'remote':(None,0)}
for name,want in cases.items():
    with Image.open(root/f'chimney-soot-{name}-off.ppm') as off, Image.open(root/f'chimney-soot-{name}-on.ppm') as on:
        assert off.size==on.size==(960,540) and off.mode==on.mode=='RGB'
        diff=ImageChops.difference(off,on)
        got=diff.getbbox(),sum(rgb!=(0,0,0) for rgb in getattr(diff,'get_flattened_data',diff.getdata)())
        assert got==want,(name,got,want)
        print(f'PASS {name}: {got}')
