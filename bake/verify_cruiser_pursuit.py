#!/usr/bin/env python3
"""Check the visible flash during the actual dusk and rain pursuit frames."""
from pathlib import Path
import sys
from PIL import Image, ImageChops

p = Path(sys.argv[1]); bands=(('dusk','red',(289,173,318,187),115,0),('rain','blue',(736,336,761,374),143,2))
for weather,kind,bounds,minimum,dominant in bands:
    old, new = [Image.open(p/f'pursuit-{weather}-{state}.ppm').convert('RGB') for state in ('off',kind)]
    diff=ImageChops.difference(old,new)
    mask=ImageChops.lighter(ImageChops.lighter(diff.getchannel('R'),diff.getchannel('G')),diff.getchannel('B')).point(lambda v: 255 if v>=10 else 0)
    box,count=mask.getbbox(),mask.histogram()[255]
    assert box and all(abs(a-b)<=8 for a,b in zip(box,bounds)) and count>=minimum,(weather,box,count)
    old_pixels,new_pixels=old.load(),new.load()
    x0,y0,x1,y1=box
    gain=[sum(max(0,new_pixels[x,y][c]-old_pixels[x,y][c]) for y in range(y0,y1) for x in range(x0,x1)) for c in range(3)]
    assert gain[dominant]>max(gain[c] for c in range(3) if c!=dominant)*1.15,(weather,gain)
    print(f'PASS pursuit {weather} {kind}: {count} pixels in {box}, channel gains {gain}')
assert len(list(p.glob('pursuit-*.ppm')))==7
