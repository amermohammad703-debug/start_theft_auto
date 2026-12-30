#!/usr/bin/env python3
"""Check matched street frames plus the visible beacon and arrival source frames."""
from pathlib import Path
import sys
from PIL import Image, ImageChops
root=Path(sys.argv[1])
map_box=(384,387,409,410) if '--cooper' in sys.argv[2:] else (417,372,440,398)
def read(n): return Image.open(root/f'beacon-{n}.ppm').convert('RGB')
def purple(im,box):
    return sum(b>r+13 and r>g+18 and b>g+36 for r,g,b in im.crop(box).getdata())
base=read('drive-control'); diff=ImageChops.difference(base,read('drive'))
assert not ImageChops.difference(base,read('manual-clear')).getbbox(), 'manual clear left a visual change'
box=diff.getbbox(); assert box and 460<box[0]<501 and 498<box[2]<530 and 120<box[1]<177 and 240<box[3]<258, box
for n,rect in [('drive',(476,147,521,249)),('drive-near',(416,132,480,285)),('walk',(447,114,499,245))]:
    pixels=purple(read(n),rect);assert pixels>23,(n,pixels)
    print(f'PASS {n}: {pixels} purple pixels in inspected local region')
assert sum(p==(240,140,247) for p in read('map').crop(map_box).getdata())>80,'map pin misplaced'
print('PASS map: violet pin at the selected chart pixel')
for n in ('drive-arrived','walk-arrived'):
    count=purple(read(n),(400,100,570,350));assert count<12,(n,count)
    print(f'PASS {n}: no world beacon in arrival frame')
assert (240,140,247) not in read('drive-arrived').crop((23,377,156,510)).getdata(),'arrival left a minimap pin'
print(f'PASS effects confined to {box}; right-click clear restores every pixel')
