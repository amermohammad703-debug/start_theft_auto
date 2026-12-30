#!/usr/bin/env python3
"""Check isolated police livery and red/blue bar frame pairs."""
from pathlib import Path
import sys
from PIL import Image, ImageChops

p = Path(sys.argv[1]); bands = {
    'skin': ((294,202,674,379),21000,None),
    'dusk-red': ((480,204,508,215),200,0),
    'dusk-blue': ((513,206,560,219),380,2),
    'rain-red': ((486,217,529,227),320,0),
    'rain-blue': ((458,216,482,225),155,2),
}

def pair(name):
    return tuple(Image.open(p/f'cruiser-{name}-{kind}.ppm').convert('RGB') for kind in ('off','on'))

for name,(bounds,minimum,color) in bands.items():
    off,on = pair(name)
    diff = ImageChops.difference(off,on)
    mask = ImageChops.lighter(ImageChops.lighter(diff.getchannel('R'),diff.getchannel('G')),diff.getchannel('B')).point(lambda v: 255 if v>=10 else 0)
    bbox,count=mask.getbbox(),mask.histogram()[255]
    assert bbox and all(abs(a-b)<=8 for a,b in zip(bbox,bounds)) and count>=minimum, (name,bbox,count)
    if color is not None:
        x0,y0,x1,y1=bbox
        old,new=off.load(),on.load()
        positive=[sum(max(0,new[x,y][c]-old[x,y][c]) for x in range(x0,x1) for y in range(y0,y1)) for c in range(3)]
        assert positive[color]>positive[2-color]*1.10, (name,positive)
    print(f'{name}: {count} changed pixels within {bbox}')
for name in ('dark','map','remote'):
    off,on = pair(name)
    assert not ImageChops.difference(off,on).getbbox(), name
    print(f'{name}: exact')
assert len(list(p.glob('cruiser-*.ppm')))==18
print('Police cruiser pixels PASS')
