#!/usr/bin/env python3
"""Check matched 960x540 litter, motion, vehicle wake, and culling captures."""
from pathlib import Path
from sys import argv

from PIL import Image, ImageChops

root = Path(argv[1])


def load(key):
    with Image.open(root / f'litter-{key}.ppm') as source:
        if source.size != (960, 540):
            raise ValueError((key, source.size))
        return source.convert('RGB')


def changed(a, b):
    return ImageChops.difference(load(a), load(b)).convert('L').point(lambda v: 255 if v >= 10 else 0)


def compare(a, b, count, roi):
    mask = changed(a, b)
    pixels = mask.histogram()[-1]
    inside = mask.crop(roi).histogram()[-1]
    if not count[0] <= pixels <= count[1] or inside != pixels:
        raise ValueError((a, b, pixels, inside, mask.getbbox()))
    print(f'{a}/{b}: {pixels} pixels, bounds {mask.getbbox()}')


for tag in ('map', 'remote'):
    if (root / f'litter-{tag}-on.ppm').read_bytes() != (root / f'litter-{tag}-off.ppm').read_bytes():
        raise ValueError(f'{tag} changed despite culling')
    print(f'{tag}: identical PPM bytes')

for tag, count, roi in (
    ('market', (450, 800), (476, 222, 618, 276)),
    ('alley', (200, 650), (451, 277, 496, 333)),
    ('dock', (850, 1400), (417, 236, 605, 290)),
    ('foundry', (850, 1500), (263, 248, 548, 452)),
    ('yard-rain', (2600, 4000), (452, 242, 656, 412)),
    ('wake', (10, 75), (493, 241, 535, 276)),
    ('car-chase', (60, 450), (10, 285, 200, 382)),
):
    compare(tag + '-on', tag + '-off', count, roi)
compare('market-drift', 'market-on', (500, 1800), (470, 221, 625, 283))
if (root / 'litter-bench-on.ppm').is_file():
    d = changed('bench-off', 'bench-on')
    if d.crop((10, 285, 200, 382)).histogram()[-1] < 45:
        raise ValueError('Paper not visible in the timed wet chase view')
    print(f'wet timed chase: {d.histogram()[-1]} affected pixels, including changes in reserved rain slots')
