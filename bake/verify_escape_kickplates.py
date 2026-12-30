#!/usr/bin/env python3
import sys
from pathlib import Path
from PIL import Image, ImageChops
root=Path(sys.argv[1]); cases={'market':((349,186,691,398),2214),'street':((470,202,561,271),138),
 'harbor-rain':((438,237,908,275),926),'foundry-rain':((349,186,689,397),2069),
 'far':(None,0),'remote':(None,0),'simplified':(None,0),'full-map':(None,0)}
for name,want in cases.items():
    with Image.open(root/f'escape-kickplates-{name}-off.ppm') as off, Image.open(root/f'escape-kickplates-{name}-on.ppm') as on:
        assert off.size==on.size==(960,540) and off.mode==on.mode=='RGB'
        diff=ImageChops.difference(off,on)
        got=diff.getbbox(),sum(rgb!=(0,0,0) for rgb in getattr(diff,'get_flattened_data',diff.getdata)())
        assert got==want,(name,got,want)
        print(f'PASS {name}: {got}')
