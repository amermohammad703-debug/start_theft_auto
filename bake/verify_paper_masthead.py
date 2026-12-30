#!/usr/bin/env python3
"""Check the HARBOR glyphs and ensure only nearby paper ink has changed."""
from pathlib import Path
from sys import argv
from PIL import Image, ImageChops

root = Path(argv[1]); close = (421, 238, 539, 266)
positive = {'market': (close, 1830), 'canal-rain': (close, 1830), 'street': ((470, 269, 492, 280), 93)}
controls = 'back far simplified full-map'.split()
expected = {f'paper-{name}-{state}.ppm' for name in (*positive, *controls) for state in ('off','on')}
assert {f.name for f in root.glob('*.ppm')} == expected
letters = tuple(zip(*('101 101 111 101 101'.split(), '010 101 111 101 101'.split(), '110 101 110 101 101'.split(),
                      '110 101 110 101 110'.split(), '111 101 101 101 111'.split(), '110 101 110 101 101'.split())))
for name in (*positive, *controls):
    before, after = [Image.open(root/f'paper-{name}-{state}.ppm').convert('RGB') for state in ('off','on')]
    assert before.size == after.size == (960, 540)
    delta = ImageChops.difference(before, after)
    if name in controls:
        assert delta.getbbox() is None, name
        print(f'PASS {name}: identical pixels')
        continue
    box, count = positive[name]
    n=sum(any(delta.getpixel((x,y))) for x in range(box[0],box[2]) for y in range(box[1],box[3]))
    assert delta.getbbox() == box and n == count, (name, delta.getbbox(), n)
    if box == close:
        for r, row in enumerate(letters):
            pattern = '0'.join(row)
            row_pixels = [sum(after.getpixel((round(423.5+5.15*c), round(240.5+5.25*r)))) for c in range(len(pattern))]
            assert all(p<125 if bit=='1' else p>190 for p,bit in zip(row_pixels,pattern)), (name,r,row_pixels)
        print(f'PASS {name}: HARBOR reads upright and left to right in pixels; {count} localized changes')
    else:
        print(f'PASS {name}: {count} localized changes')
