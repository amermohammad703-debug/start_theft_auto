#!/usr/bin/env python3
import sys
from pathlib import Path
from PIL import Image, ImageChops
folder=Path(sys.argv[1])
expected={'market':((394,223,566,312),3372),'canal-rain':((394,223,566,312),3372),
          'street':((465,265,497,294),201),'back':(None,0),'far':(None,0),
          'simplified':(None,0),'full-map':(None,0)}
for name,want in expected.items():
    with Image.open(folder/f'paper-bezel-{name}-off.ppm') as off, Image.open(folder/f'paper-bezel-{name}-on.ppm') as on:
        assert off.size == on.size == (960,540) and off.mode == on.mode == 'RGB'
        diff=ImageChops.difference(off,on)
        got=diff.getbbox(),sum(rgb!=(0,0,0) for rgb in getattr(diff,'get_flattened_data',diff.getdata)())
        assert got == want,(name,got,want)
        if name in ('market','canal-rain'):
            assert diff.crop((411,236,549,300)).getbbox() is None, 'Print pixels changed'
        print(f'PASS {name}: {got}')
