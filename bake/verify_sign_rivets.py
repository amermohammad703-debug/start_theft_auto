#!/usr/bin/env python3
import sys
from pathlib import Path
from PIL import Image, ImageChops
root=Path(sys.argv[1]); cases={'harbour':((103,271,857,301),111),'rain':((103,271,857,301),112),'anvil':((100,271,853,301),112),'vinyl':((102,255,858,288),124),'far':(None,0),'map-control':(None,0)}
for name,want in cases.items():
    with Image.open(root/f'sign-rivets-{name}-off.ppm') as off, Image.open(root/f'sign-rivets-{name}-on.ppm') as on:
        assert off.size==on.size==(960,540) and off.mode==on.mode=='RGB'
        diff=ImageChops.difference(off,on)
        hits=[(i%960,i//960) for i,rgb in enumerate(getattr(diff,'get_flattened_data',diff.getdata)()) if rgb!=(0,0,0)]
        got=diff.getbbox(),len(hits)
        assert got==want,(name,got,want)
        if hits:
            assert all(x<117 or x>838 for x,y in hits),(name,'Lettering changed')
            assert {x>480 for x,y in hits}=={False,True},(name,'One end missing')
        print(f'PASS {name}: {got}')
