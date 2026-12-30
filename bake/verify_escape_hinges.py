#!/usr/bin/env python3
import sys
from pathlib import Path
from PIL import Image, ImageChops
root=Path(sys.argv[1]); cases={'market':((629,330,684,351),316), 'harbor-rain':((440,269,523,293),536),
 'foundry-rain':((364,385,438,416),349), 'street':((546,268,564,275),43), 'far':(None,0),
 'simplified':(None,0),'remote':(None,0),'full-map':(None,0)}
for name,want in cases.items():
    with Image.open(root/f'escape-hinges-{name}-off.ppm') as off, Image.open(root/f'escape-hinges-{name}-on.ppm') as on:
        assert off.size==on.size==(960,540) and off.mode==on.mode=='RGB'
        diff=ImageChops.difference(off,on)
        got=diff.getbbox(),sum(rgb!=(0,0,0) for rgb in getattr(diff,'get_flattened_data',diff.getdata)())
        assert got==want,(name,got,want)
        print(f'PASS {name}: {got}')
