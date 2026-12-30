#!/usr/bin/env python3
"""Check matched cameras for an isolated pedestrian silhouette, stride change, and unchanged sky."""
from pathlib import Path
from PIL import Image, ImageChops
import sys
root=Path(sys.argv[1]); frame=lambda k:Image.open(root/f'east-walk-{k}.ppm').convert('RGB')
for name in ('anvil','north','outer'):
    diff=ImageChops.difference(frame(name),frame(name+'-off'))
    altered=sum(sum(p)>36 for p in diff.get_flattened_data())
    assert altered>600 and diff.crop((0,0,960,105)).getbbox() is None,(name,altered)
    print(f'PASS {name}: {altered} changed pixels, sky unchanged')
stride=ImageChops.difference(frame('anvil'),frame('anvil-phase'))
assert sum(sum(p)>36 for p in stride.get_flattened_data())>800
x,y,z,w=stride.getbbox()
assert 475<=x<z<=722 and 215<=y<w<=457,(x,y,z,w)
print('PASS visible stride difference isolated to the shopper and immediate ground')
