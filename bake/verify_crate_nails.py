#!/usr/bin/env python3
import sys
from pathlib import Path
from PIL import Image, ImageChops
root=Path(sys.argv[1]); cases={'yard-dry':((391,222,547,416),102),'yard-rain':((436,169,599,427),116),'street-view':((442,247,497,325),10),'far':(None,0),'silhouette':(None,0),'map-control':(None,0)}
for name,want in cases.items():
    with Image.open(root/f'crate-nails-{name}-off.ppm') as off, Image.open(root/f'crate-nails-{name}-on.ppm') as on:
        assert off.size==on.size==(960,540) and off.mode==on.mode=='RGB'
        diff=ImageChops.difference(off,on)
        got=diff.getbbox(),sum(rgb!=(0,0,0) for rgb in getattr(diff,'get_flattened_data',diff.getdata)())
        assert got==want,(name,got,want)
        print(f'PASS {name}: {got}')
