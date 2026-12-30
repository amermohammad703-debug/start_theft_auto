#!/usr/bin/env python3
"""Check the new blade and pavement in fixed old/new route frames."""
from pathlib import Path
import sys
from PIL import Image, ImageChops

before, after = map(Path, sys.argv[1:3])
views = {'drive': (280, 82, 466, 119), 'close': (344, 124, 651, 191),
         'junction': (289, 235, 499, 346)}

def diff(name):
    image = ImageChops.difference(Image.open(before / name).convert('RGB'), Image.open(after / name).convert('RGB'))
    assert image.size == (960, 540)
    return image

for view, sign in views.items():
    delta = diff(f'dock-return-{view}.ppm')
    patch = delta.crop(sign)
    pixels = patch.get_flattened_data() if hasattr(patch, 'get_flattened_data') else patch.getdata()
    hits = sum(max(pixel) > 20 for pixel in pixels)
    assert hits > 3000, (view, hits)
    assert not delta.crop((747, 430, 924, 500)).getbbox(), (view, 'pavement changed')
    print(f'PASS {view}: {hits} strong marker-patch differences; 12,390 identical pavement-control pixels')
assert not diff('dock-return-after-turn.ppm').crop((634, 229, 768, 335)).getbbox(), 'Old Dock Link sign changed'
assert not diff('arrival-foundry-close.ppm').crop((395, 229, 591, 253)).getbbox(), 'Inbound Foundry sign changed'
for view in ('drive','close'):
    assert not diff(f'arrival-market-{view}.ppm').getbbox(), 'Market approach changed'
print('PASS existing Dock Link and Foundry sign patches unchanged; both Market approaches pixel-identical')
