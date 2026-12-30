#!/usr/bin/env python3
import sys
from pathlib import Path
from PIL import Image, ImageChops
folder=Path(sys.argv[1])
expected={'roof-dry':((430,224,562,350),475),'roof-rain':((408,224,530,350),367),
          'back':((373,316,584,348),37),'street':((532,260,539,262),3),
          'far':(None,0),'simplified':(None,0),'map-control':(None,0)}
for name, want in expected.items():
    with Image.open(folder/f'billboard-anchors-{name}-off.ppm') as off, Image.open(folder/f'billboard-anchors-{name}-on.ppm') as on:
        assert off.size == on.size == (960,540) and off.mode == on.mode == 'RGB'
        diff=ImageChops.difference(off,on)
        got=diff.getbbox(),sum(rgb!=(0,0,0) for rgb in getattr(diff,'get_flattened_data',diff.getdata)())
        assert got == want,(name,got,want)
        print(f'PASS {name}: {got}')
