#!/usr/bin/env python3
import sys
from pathlib import Path
from PIL import Image, ImageChops
root=Path(sys.argv[1]); cases={'market-dry':((351,207,513,397),385), 'dock-rain':((351,207,513,397),385),
 'street-view':((439,247,478,302),29), 'far':(None,0), 'silhouette':(None,0), 'map-control':(None,0)}
for name,want in cases.items():
    with Image.open(root/f'carton-labels-{name}-off.ppm') as off, Image.open(root/f'carton-labels-{name}-on.ppm') as on:
        assert off.size==on.size==(960,540) and off.mode==on.mode=='RGB'
        diff=ImageChops.difference(off,on)
        got=diff.getbbox(),sum(rgb!=(0,0,0) for rgb in getattr(diff,'get_flattened_data',diff.getdata)())
        assert got==want,(name,got,want)
        print(f'PASS {name}: {got}')
