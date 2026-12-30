#!/usr/bin/env python3
"""Compare matched lens-only captures at the stock yard impact."""
import sys
from pathlib import Path
from PIL import Image, ImageChops

lit = {
    'day-front': ((302, 265, 445, 316), 300),
    'wet-front': ((302, 265, 445, 316), 300),
    'wet-rear': ((680, 291, 721, 336), 75),
    'yard': ((374, 271, 468, 315), 80),
    'chase': ((555, 231, 634, 278), 60),
    # The player bonnet hides most of the parked car's bulbs in this view.
    'default-chase': ((476, 269, 504, 292), 4),
    'bench': ((555, 231, 634, 278), 60),
}
p = Path(sys.argv[1]); count = 0
for shot in (*lit, 'map', 'remote', 'dark-beat', 'expired', 'slow'):
    off, on = (p/f'alarm-{shot}-{state}.ppm' for state in ('off', 'on'))
    if shot == 'bench' and not off.exists() and not on.exists():
        continue
    if shot not in lit:
        assert off.read_bytes()==on.read_bytes(), shot
        print(f'PASS {shot}: byte identical')
        continue
    with Image.open(off) as a, Image.open(on) as b:
        assert a.size == b.size == (960,540) and a.mode == b.mode == 'RGB', shot
        diff = ImageChops.difference(a, b)
        mask = diff.convert('L').point(lambda x:255 if x>=10 else 0)
    box=diff.getbbox(); vis=mask.histogram()[-1]
    (x0,y0,x1,y1), minimum = lit[shot]
    assert vis>=minimum and box and x0<=box[0]<box[2]<=x1 and y0<=box[1]<box[3]<=y1,(shot,vis,box)
    if shot in ('day-front','wet-front'):
        # Both sides of the grille reach distinct existing white and amber lenses.
        with Image.open(on) as img:
            for gate in ((316,275,337,300),(390,280,434,304)):
                pixels=list(img.crop(gate).getdata())
                assert sum(r>175 and g>174 and b>153 and abs(r-b)<84 for r,g,b in pixels)>7, (shot,gate,'white')
                assert sum(r>176 and 96<g<203 and b<104 for r,g,b in pixels)>7, (shot,gate,'amber')
    print(f'PASS {shot}: {vis} visible changed pixels; exact RGB changes bounded to {box}')
    count+=1
assert count>=6
