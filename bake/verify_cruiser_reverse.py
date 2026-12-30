#!/usr/bin/env python3
"""Confirm that only the existing rear inserts change while backing to patrol."""
from pathlib import Path
from sys import argv
from PIL import Image, ImageChops

root = Path(argv[1]); front = (415, 313, 545, 317); street = (317, 301, 351, 319)
positive = {'backing-day': (front, 112), 'backing-rain': (front, 112), 'street-rain': (street, 22)}
controls = 'front stationary patrol chase full-map'.split()
assert len(list(root.glob('*.ppm'))) == 16
for name in (*positive, *controls):
    before, after = [Image.open(root/f'cruiser-reverse-{name}-{s}.ppm').convert('RGB') for s in ('off', 'on')]
    assert before.size == after.size == (960, 540)
    diff = ImageChops.difference(before, after)
    if name in controls:
        assert diff.getbbox() is None, name
        print(f'PASS {name}: identical pixels')
        continue
    box, count = positive[name]
    assert diff.getbbox() == box, name
    hits = [(x, y) for y in range(box[1], box[3]) for x in range(box[0], box[2]) if any(diff.getpixel((x, y)))]
    assert len(hits) == count, (name, len(hits))
    if box == front:
        left = sum(x < 435 for x,y in hits); right = sum(x > 524 for x,y in hits)
        assert left == right == 56, (name, left, right)
        assert all(min(after.getpixel(q))>235 and sum(after.getpixel(q))>sum(before.getpixel(q))+300 for q in hits), name
    else:
        assert all(sum(after.getpixel(q))>sum(before.getpixel(q)) for q in hits), name
    print(f'PASS {name}: {count} localized reverse-lens pixels')
