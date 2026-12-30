#!/usr/bin/env python3
import sys
from pathlib import Path
from PIL import Image, ImageChops
root=Path(sys.argv[1]); changed=((84,437,96,452),98); unchanged=(None,0)
cases={n:changed if n in ('seated','driving-rain') else unchanged for n in ('foot','boarding','seated','driving-rain','map-control','hidden','exiting','exited')}
for name,want in cases.items():
    with Image.open(root/f'radar-driver-{name}-off.ppm') as off, Image.open(root/f'radar-driver-{name}-on.ppm') as on:
        assert off.size==on.size==(960,540) and off.mode==on.mode=='RGB'
        diff=ImageChops.difference(off,on)
        got=diff.getbbox(),sum(rgb!=(0,0,0) for rgb in getattr(diff,'get_flattened_data',diff.getdata)())
        assert got==want,(name,got,want)
        print(f'PASS {name}: {got}')
