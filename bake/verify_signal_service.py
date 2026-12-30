#!/usr/bin/env python3
import sys
from pathlib import Path
from PIL import Image, ImageChops
root=Path(sys.argv[1]); cases={'market':((276,209,635,540),3364),'street':((429,300,595,383),164),
 'rear':((514,403,572,434),631),'far':((457,264,679,307),38),'cooper':((459,247,898,312),1907),
 'foundry-rain':((459,209,644,312),1513),'disabled':(None,0),'full-map':((276,511,378,540),1464)}
for name,want in cases.items():
    with Image.open(root/f'signal-service-{name}-off.ppm') as off, Image.open(root/f'signal-service-{name}-on.ppm') as on:
        assert off.size==on.size==(960,540) and off.mode==on.mode=='RGB'
        diff=ImageChops.difference(off,on)
        got=diff.getbbox(),sum(rgb!=(0,0,0) for rgb in getattr(diff,'get_flattened_data',diff.getdata)())
        assert got==want,(name,got,want)
        if name=='full-map': assert not diff.crop((0,0,960,511)).getbbox(), 'map panel changed'
        print(f'PASS {name}: {got}')
