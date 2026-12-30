#!/usr/bin/env python3
import sys
from pathlib import Path
from PIL import Image, ImageChops
root=Path(sys.argv[1]); cases={'dry':((262,258,692,285),2132),'rain':((262,258,692,285),2026),'approach':((407,268,554,272),132),'far':(None,0),'map-control':(None,0)}
for name,want in cases.items():
    with Image.open(root/f'foundry-paint-{name}-off.ppm') as off, Image.open(root/f'foundry-paint-{name}-on.ppm') as on:
        assert off.size==on.size==(960,540) and off.mode==on.mode=='RGB'
        diff=ImageChops.difference(off,on)
        got=diff.getbbox(),sum(rgb!=(0,0,0) for rgb in getattr(diff,'get_flattened_data',diff.getdata)())
        assert got==want,(name,got,want)
        print(f'PASS {name}: {got}')
