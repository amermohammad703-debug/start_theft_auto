#!/usr/bin/env python3
import sys
from pathlib import Path
from PIL import Image, ImageChops
root=Path(sys.argv[1]); cases={'near-pin':((78,400,93,415),108), 'close-ring':((78,400,92,414),105),
 'far-pin-rain':((104,481,118,495),112), 'full-map':(None,0), 'no-chase':(None,0), 'no-pin':(None,0), 'other-bearing':(None,0)}
def pixels(im):return list(getattr(im,'get_flattened_data',im.getdata)())
for name,want in cases.items():
    with Image.open(root/f'radar-spacing-{name}-off.ppm') as off, Image.open(root/f'radar-spacing-{name}-on.ppm') as on:
        assert off.size==on.size==(960,540) and off.mode==on.mode=='RGB'
        diff=ImageChops.difference(off,on)
        got=diff.getbbox(),sum(rgb!=(0,0,0) for rgb in pixels(diff))
        assert got==want,(name,got,want)
        if want[0]:
            area=(15,369,163,515)
            pin=lambda im:{i for i,rgb in enumerate(pixels(im.crop(area))) if rgb==(240,140,247)}
            assert len(pin(off))>15 and pin(off)==pin(on),name
            assert off.crop(want[0]).tobytes()!=on.crop(want[0]).tobytes(),name
        print(f'PASS {name}: {got}')
