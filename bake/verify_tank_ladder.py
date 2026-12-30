#!/usr/bin/env python3
import sys
from pathlib import Path
from PIL import Image, ImageChops
root=Path(sys.argv[1]); cases={'market':((468,165,515,274),327), 'harbor-rain':((394,144,425,242),286),
 'east-rain':((545,147,576,265),287), 'street':((459,198,468,226),21), 'far':(None,0),
 'simplified':(None,0),'east-unloaded':(None,0),'full-map':(None,0)}
for name,want in cases.items():
    with Image.open(root/f'tank-ladder-{name}-off.ppm') as off, Image.open(root/f'tank-ladder-{name}-on.ppm') as on:
        assert off.size == on.size == (960,540) and off.mode == on.mode == 'RGB'
        diff=ImageChops.difference(off,on)
        got=diff.getbbox(),sum(rgb!=(0,0,0) for rgb in getattr(diff,'get_flattened_data',diff.getdata)())
        assert got==want,(name,got,want)
        print(f'PASS {name}: {got}')
